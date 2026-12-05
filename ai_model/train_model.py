import os
import tensorflow as tf
import tensorflow_datasets as tfds
from tensorflow.keras.applications import MobileNetV3Small
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout
from tensorflow.keras.models import Model
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping

# Define the target classes we want to keep
TARGET_PLANTS = ['Corn', 'Grape', 'Pepper', 'Potato', 'Tomato']
BATCH_SIZE = 32
IMG_SIZE = (224, 224)
EPOCHS = 10  # Set to a low number for initial testing/demo

def filter_dataset(dataset, info):
    """Filters the dataset to only include classes from TARGET_PLANTS."""
    # Get all class names
    class_names = info.features['label'].names
    
    # Identify which class indices belong to our target plants
    target_indices = []
    target_class_names = []
    
    for i, name in enumerate(class_names):
        plant_name = name.split('___')[0]
        if any(target in plant_name for target in TARGET_PLANTS):
            target_indices.append(i)
            target_class_names.append(name)
            
    print(f"Filtering dataset to {len(target_indices)} classes out of {len(class_names)}")
    print("Selected classes:", target_class_names)
    
    # Create a mapping from old class index to new class index (0 to N-1)
    # We use a lookup table for efficient mapping in tf.data
    keys_tensor = tf.constant(target_indices, dtype=tf.int64)
    vals_tensor = tf.constant(list(range(len(target_indices))), dtype=tf.int64)
    initializer = tf.lookup.KeyValueTensorInitializer(keys_tensor, vals_tensor)
    table = tf.lookup.StaticHashTable(initializer, default_value=-1)

    def filter_fn(image, label):
        # Keep only if the label is in our target indices
        return tf.reduce_any(tf.equal(label, target_indices))
        
    def map_fn(image, label):
        # Resize image and map label to new index
        image = tf.image.resize(image, IMG_SIZE)
        # MobileNetV3 expects pixels in [0, 255], preprocess_input handles scaling if needed, 
        # but tf.keras.applications.mobilenet_v3 has a built-in rescaling
        new_label = table.lookup(label)
        return image, new_label

    filtered_ds = dataset.filter(filter_fn).map(map_fn, num_parallel_calls=tf.data.AUTOTUNE)
    return filtered_ds, target_class_names

def main():
    print("Loading PlantVillage dataset...")
    # Load dataset. PlantVillage doesn't have a pre-defined test split in TFDS.
    # We will split the train split into train/val.
    (ds_train, ds_val), ds_info = tfds.load(
        'plant_village',
        split=['train[:80%]', 'train[80%:]'],
        as_supervised=True,
        with_info=True
    )
    
    # Filter datasets
    print("Filtering training data...")
    train_ds, target_class_names = filter_dataset(ds_train, ds_info)
    print("Filtering validation data...")
    val_ds, _ = filter_dataset(ds_val, ds_info)
    
    # Save class names for inference later
    with open('class_names.txt', 'w') as f:
        for name in target_class_names:
            f.write(name + '\n')
            
    NUM_CLASSES = len(target_class_names)

    # Optimize datasets for training
    train_ds = train_ds.shuffle(1000).batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)
    val_ds = val_ds.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)
    
    print("Building model...")
    # Load pre-trained MobileNetV3
    base_model = MobileNetV3Small(
        input_shape=IMG_SIZE + (3,),
        include_top=False,
        weights='imagenet'
    )
    base_model.trainable = False  # Freeze base model
    
    # Add custom classification head
    x = base_model.output
    x = GlobalAveragePooling2D()(x)
    x = Dropout(0.2)(x)
    outputs = Dense(NUM_CLASSES, activation='softmax')(x)
    
    model = Model(inputs=base_model.input, outputs=outputs)
    
    model.compile(
        optimizer=Adam(learning_rate=0.001),
        loss='sparse_categorical_crossentropy',
        metrics=['accuracy']
    )
    
    model.summary()
    
    # Callbacks
    callbacks = [
        ModelCheckpoint('plantguard_model.h5', save_best_only=True, monitor='val_accuracy'),
        EarlyStopping(patience=3, restore_best_weights=True)
    ]
    
    print("Starting training...")
    history = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=EPOCHS,
        callbacks=callbacks
    )
    
    print("Training complete! Model saved as plantguard_model.h5")

if __name__ == '__main__':
    main()
