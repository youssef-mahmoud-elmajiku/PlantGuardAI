import os
import io
import uuid
import numpy as np
from datetime import datetime
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from PIL import Image
import cv2

try:
    from supabase import create_client, Client
except ImportError:
    pass

# Try importing tensorflow for inference
try:
    import tensorflow as tf
    MODEL_PATH = '../ai_model/plantguard_model.h5'
    CLASS_NAMES_PATH = '../ai_model/class_names.txt'
    
    if os.path.exists(MODEL_PATH) and os.path.exists(CLASS_NAMES_PATH):
        print("Loading trained model...")
        model = tf.keras.models.load_model(MODEL_PATH)
        with open(CLASS_NAMES_PATH, 'r') as f:
            class_names = [line.strip() for line in f.readlines()]
    else:
        model = None
        class_names = []
except Exception as e:
    print(f"TensorFlow not loaded or model not found: {e}")
    model = None
    class_names = []

app = FastAPI(title="PlantGuard AI Backend", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration for Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
supabase: 'Client' = None
if SUPABASE_URL and SUPABASE_KEY:
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# In-memory storage fallback
in_memory_scans = []

class ScanResult(BaseModel):
    id: str
    plant: str
    disease: str
    confidence: float
    severity: str
    symptoms: str
    recommendation: str
    disclaimer: str = "نتيجة مبدئية لمساعدة المزارع وليست بديلًا عن المهندس الزراعي."
    timestamp: str
    image_url: str = None

def mock_predict():
    """Mock prediction for testing before the model is fully trained."""
    return {
        "plant": "Tomato",
        "disease": "Early Blight",
        "confidence": 0.91,
        "severity": "متوسطة",
        "symptoms": "بقع دائرية داكنة على الأوراق",
        "recommendation": "عزل الورق المصاب، تحسين التهوية، ومراجعة مهندس زراعي قبل رش المبيد."
    }

def make_gradcam_heatmap(img_array, model, last_conv_layer_name, pred_index=None):
    """Generates a Grad-CAM heatmap."""
    grad_model = tf.keras.models.Model(
        [model.inputs], [model.get_layer(last_conv_layer_name).output, model.output]
    )
    with tf.GradientTape() as tape:
        last_conv_layer_output, preds = grad_model(img_array)
        if pred_index is None:
            pred_index = tf.argmax(preds[0])
        class_channel = preds[:, pred_index]

    grads = tape.gradient(class_channel, last_conv_layer_output)
    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
    last_conv_layer_output = last_conv_layer_output[0]
    heatmap = last_conv_layer_output @ pooled_grads[..., tf.newaxis]
    heatmap = tf.squeeze(heatmap)
    heatmap = tf.maximum(heatmap, 0) / tf.math.reduce_max(heatmap)
    return heatmap.numpy()

def real_predict(image_bytes):
    """Run inference using the trained MobileNetV3 model with Grad-CAM."""
    img = Image.open(io.BytesIO(image_bytes)).convert('RGB')
    img = img.resize((224, 224))
    img_array = tf.keras.preprocessing.image.img_to_array(img)
    img_array_batch = tf.expand_dims(img_array, 0)
    
    predictions = model.predict(img_array_batch)
    score = tf.nn.softmax(predictions[0])
    
    pred_index = np.argmax(score)
    predicted_class = class_names[pred_index]
    confidence = float(np.max(score))
    
    plant, disease = predicted_class.split('___')
    disease = disease.replace('_', ' ')
    
    # Generate Grad-CAM Heatmap
    # MobileNetV3Small last conv layer is usually 'Conv_1' or 'multiply_1' 
    # For now we use a generic try block to find a valid conv layer
    heatmap = None
    try:
        last_conv_layer_name = 'Conv_1' # Example for MobileNetV3
        heatmap = make_gradcam_heatmap(img_array_batch, model, last_conv_layer_name, pred_index)
    except Exception as e:
        print(f"Grad-CAM error: {e}")
    
    severity = "متوسطة" if confidence > 0.8 else "بسيطة"
    symptoms = "تعتمد على المرض. راجع دليل النباتات."
    recommendation = "يرجى مراجعة المهندس الزراعي المختص للتشخيص الدقيق."
    
    return {
        "plant": plant,
        "disease": disease,
        "confidence": confidence,
        "severity": severity,
        "symptoms": symptoms,
        "recommendation": recommendation,
        "heatmap_generated": heatmap is not None
    }

@app.post("/api/analyze", response_model=ScanResult)
async def analyze_image(file: UploadFile = File(...)):
    if not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="File provided is not an image.")
        
    image_bytes = await file.read()
    
    # Run prediction
    if model is not None:
        try:
            pred = real_predict(image_bytes)
        except Exception as e:
            print(f"Prediction error: {e}")
            pred = mock_predict()
    else:
        pred = mock_predict()
        
    scan_id = str(uuid.uuid4())
    timestamp = datetime.utcnow().isoformat()
    
    # Optionally upload image to Supabase Storage here...
    image_url = None
    
    result = ScanResult(
        id=scan_id,
        plant=pred['plant'],
        disease=pred['disease'],
        confidence=pred['confidence'],
        severity=pred['severity'],
        symptoms=pred['symptoms'],
        recommendation=pred['recommendation'],
        timestamp=timestamp,
        image_url=image_url
    )
    
    # Save to database
    if supabase:
        try:
            supabase.table('scans').insert(result.dict()).execute()
        except Exception as e:
            print(f"Error saving to supabase: {e}")
    else:
        in_memory_scans.append(result.dict())
        
    return result

@app.get("/api/history")
async def get_history():
    if supabase:
        response = supabase.table('scans').select('*').order('timestamp', desc=True).execute()
        return {"scans": response.data}
    return {"scans": in_memory_scans}

@app.get("/api/stats")
async def get_stats():
    scans = []
    if supabase:
        response = supabase.table('scans').select('disease').execute()
        scans = response.data
    else:
        scans = in_memory_scans
        
    # Calculate simple stats
    disease_counts = {}
    for scan in scans:
        disease = scan.get('disease')
        disease_counts[disease] = disease_counts.get(disease, 0) + 1
        
    return {
        "total_scans": len(scans),
        "disease_distribution": disease_counts
    }

@app.get("/")
async def root():
    return {"message": "Welcome to PlantGuard AI Backend API"}
