import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'dart:io';

void main() {
  runApp(const PlantGuardApp());
}

class PlantGuardApp extends StatelessWidget {
  const PlantGuardApp({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'PlantGuard AI',
      theme: ThemeData(
        primarySwatch: Colors.green,
        scaffoldBackgroundColor: const Color(0xFF0F172A), // Dark mode
        textTheme: const TextTheme(
          bodyMedium: TextStyle(color: Colors.white),
        ),
      ),
      home: const HomeScreen(),
      builder: (context, child) {
        return Directionality(
          textDirection: TextDirection.rtl,
          child: child!,
        );
      },
    );
  }
}

class HomeScreen extends StatefulWidget {
  const HomeScreen({Key? key}) : super(key: key);

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  File? _image;
  bool _isLoading = false;
  Map<String, dynamic>? _result;

  Future<void> _pickImage(ImageSource source) async {
    final picker = ImagePicker();
    final pickedFile = await picker.pickImage(source: source);
    
    if (pickedFile != null) {
      setState(() {
        _image = File(pickedFile.path);
        _result = null;
      });
      _analyzeImage();
    }
  }

  Future<void> _analyzeImage() async {
    setState(() => _isLoading = true);
    
    // In a real app, you would send an HTTP POST request to:
    // http://<BACKEND_URL>/api/analyze
    // For this mockup, we simulate a delay and a mock response.
    await Future.delayed(const Duration(seconds: 2));
    
    setState(() {
      _isLoading = false;
      _result = {
        'plant': 'طماطم',
        'disease': 'اللفحة المبكرة',
        'confidence': 0.91,
        'severity': 'متوسطة',
        'symptoms': 'بقع دائرية داكنة على الأوراق',
        'recommendation': 'عزل الورق المصاب، تحسين التهوية، ثم مراجعة مهندس زراعي قبل استخدام أي مبيد.',
        'disclaimer': 'نتيجة مبدئية لمساعدة المزارع وليست بديلًا عن المهندس الزراعي.'
      };
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('PlantGuard AI 🌿'),
        backgroundColor: Colors.green.shade800,
        centerTitle: true,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'اكتشاف أمراض النباتات بذكاء',
              style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold, color: Colors.greenAccent),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 20),
            
            // Image Preview Area
            Container(
              height: 250,
              decoration: BoxDecoration(
                color: Colors.blueGrey.shade900,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: Colors.green.shade800, width: 2),
              ),
              child: _image != null 
                  ? ClipRRect(
                      borderRadius: BorderRadius.circular(14),
                      child: Image.file(_image!, fit: BoxFit.cover),
                    )
                  : const Center(
                      child: Text('التقط صورة لورقة النبات', style: TextStyle(color: Colors.grey)),
                    ),
            ),
            
            const SizedBox(height: 20),
            
            // Action Buttons
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceEvenly,
              children: [
                ElevatedButton.icon(
                  onPressed: () => _pickImage(ImageSource.camera),
                  icon: const Icon(Icons.camera_alt),
                  label: const Text('الكاميرا'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.green.shade600,
                    padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                  ),
                ),
                ElevatedButton.icon(
                  onPressed: () => _pickImage(ImageSource.gallery),
                  icon: const Icon(Icons.photo_library),
                  label: const Text('المعرض'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.blueGrey.shade700,
                    padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                  ),
                ),
              ],
            ),
            
            const SizedBox(height: 30),
            
            // Results Area
            if (_isLoading)
              const Center(child: CircularProgressIndicator(color: Colors.greenAccent)),
              
            if (_result != null && !_isLoading)
              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: Colors.green.shade900.withOpacity(0.3),
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(color: Colors.greenAccent.withOpacity(0.5)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text('النبات: ${_result!['plant']}', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                        Text('الثقة: ${(_result!['confidence'] * 100).toInt()}%', style: const TextStyle(color: Colors.greenAccent)),
                      ],
                    ),
                    const Divider(color: Colors.grey),
                    Text('المرض: ${_result!['disease']}', style: const TextStyle(fontSize: 18, color: Colors.redAccent)),
                    const SizedBox(height: 5),
                    Text('الخطورة: ${_result!['severity']}'),
                    const SizedBox(height: 10),
                    const Text('الأعراض الشائعة:', style: TextStyle(fontWeight: FontWeight.bold, color: Colors.amber)),
                    Text(_result!['symptoms']),
                    const SizedBox(height: 10),
                    const Text('الإجراء المقترح:', style: TextStyle(fontWeight: FontWeight.bold, color: Colors.lightBlueAccent)),
                    Text(_result!['recommendation']),
                    const SizedBox(height: 15),
                    Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(color: Colors.red.withOpacity(0.2), borderRadius: BorderRadius.circular(8)),
                      child: Text(
                        _result!['disclaimer'],
                        style: const TextStyle(fontSize: 12, color: Colors.white70),
                        textAlign: TextAlign.center,
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}
