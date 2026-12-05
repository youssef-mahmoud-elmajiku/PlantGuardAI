'use client';
import React, { useState, useEffect } from 'react';

export default function Dashboard() {
  const [stats, setStats] = useState({ total: 0, diseased: 0, healthy: 0 });
  const [scans, setScans] = useState<any[]>([]);

  useEffect(() => {
    // Fetch from Backend API
    fetch('http://localhost:8000/api/history')
      .then(res => res.json())
      .then(data => {
        if (data.scans && data.scans.length > 0) {
          setScans(data.scans);
          
          // Calculate stats
          const diseased = data.scans.filter((s: any) => s.disease !== 'healthy' && s.disease !== 'سليمة').length;
          setStats({
            total: data.scans.length,
            diseased: diseased,
            healthy: data.scans.length - diseased
          });
        } else {
          // Fallback demo data if backend is empty
          setStats({ total: 145, diseased: 32, healthy: 113 });
          setScans([
            { id: '1', plant: 'طماطم', disease: 'اللفحة المبكرة', confidence: 0.91, severity: 'متوسطة', timestamp: 'منذ 10 دقائق', status: 'بحاجة للمراجعة' },
            { id: '2', plant: 'بطاطس', disease: 'سليمة', confidence: 0.98, severity: 'لا يوجد', timestamp: 'منذ 1 ساعة', status: 'معتمدة' },
          ]);
        }
      })
      .catch(err => {
        console.error("Failed to fetch from backend", err);
      });
  }, []);

  return (
    <div className="min-h-screen p-8 animate-fade-in">
      <header className="flex justify-between items-center mb-10">
        <div>
          <h1 className="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-emerald-400 to-cyan-400">
            PlantGuard AI
          </h1>
          <p className="text-slate-400 mt-1">نظام ذكي لاكتشاف أمراض النباتات 🌿</p>
        </div>
        <div className="flex gap-4">
          <button className="glass px-6 py-2 rounded-full text-emerald-400 hover:bg-emerald-400/10 transition-colors">
            تحديث البيانات
          </button>
          <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-emerald-500 to-cyan-500 shadow-[0_0_15px_rgba(16,185,129,0.5)]"></div>
        </div>
      </header>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-10">
        <StatCard title="إجمالي الفحوصات" value={stats.total} icon="📊" delay="0s" />
        <StatCard title="حالات مصابة" value={stats.diseased} icon="⚠️" delay="0.1s" color="text-rose-400" />
        <StatCard title="حالات سليمة" value={stats.healthy} icon="✅" delay="0.2s" color="text-emerald-400" />
        <StatCard title="دقة النموذج (المتوسط)" value="94%" icon="🧠" delay="0.3s" color="text-cyan-400" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Main Chart / Heatmap Area */}
        <div className="lg:col-span-2 glass rounded-2xl p-6 hover-lift">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-xl font-semibold">خريطة انتشار الأمراض (Heatmap)</h2>
            <select className="bg-slate-800/50 border border-slate-700 rounded-lg px-3 py-1 text-sm outline-none focus:border-emerald-500">
              <option>آخر 7 أيام</option>
              <option>آخر شهر</option>
            </select>
          </div>
          <div className="h-72 w-full rounded-xl bg-slate-800/50 border border-slate-700/50 flex items-center justify-center relative overflow-hidden">
             {/* Mock map visualization */}
             <div className="absolute inset-0 opacity-20" style={{ backgroundImage: 'radial-gradient(circle at 30% 40%, rgba(244,63,94,0.4) 0%, transparent 20%), radial-gradient(circle at 70% 60%, rgba(16,185,129,0.4) 0%, transparent 20%)' }}></div>
             <p className="text-slate-500 z-10">سيتم ربط الخريطة الحية هنا بناءً على إحداثيات المزارع</p>
          </div>
        </div>

        {/* Recent Scans */}
        <div className="glass rounded-2xl p-6 hover-lift flex flex-col">
          <h2 className="text-xl font-semibold mb-6">أحدث الفحوصات</h2>
          <div className="flex-1 overflow-y-auto pr-2 space-y-4">
            {scans.map(scan => (
              <div key={scan.id} className="p-4 rounded-xl bg-slate-800/40 border border-slate-700/50 hover:bg-slate-800/80 transition-colors cursor-pointer">
                <div className="flex justify-between items-start mb-2">
                  <span className="font-medium text-lg">{scan.plant}</span>
                  <span className={`text-xs px-2 py-1 rounded-full ${
                    scan.status === 'عاجل' ? 'bg-rose-500/20 text-rose-400' :
                    scan.status === 'معتمدة' ? 'bg-emerald-500/20 text-emerald-400' : 'bg-amber-500/20 text-amber-400'
                  }`}>
                    {scan.status}
                  </span>
                </div>
                <p className="text-slate-300 text-sm mb-3">النتيجة: <span className={scan.disease === 'سليمة' ? 'text-emerald-400' : 'text-rose-400'}>{scan.disease}</span></p>
                <div className="flex justify-between items-center text-xs text-slate-500">
                  <span>دقة: {(scan.confidence * 100).toFixed(0)}%</span>
                  <span>{scan.timestamp ? new Date(scan.timestamp).toLocaleString('ar-EG') : 'غير معروف'}</span>
                </div>
              </div>
            ))}
          </div>
          <button className="w-full mt-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 transition-colors text-sm text-emerald-400">
            عرض كل الفحوصات
          </button>
        </div>
      </div>
    </div>
  );
}

function StatCard({ title, value, icon, delay, color = "text-white" }: { title: string, value: any, icon: string, delay: string, color?: string }) {
  return (
    <div 
      className="glass rounded-2xl p-6 hover-lift"
      style={{ animationDelay: delay }}
    >
      <div className="flex justify-between items-start">
        <div>
          <p className="text-slate-400 text-sm mb-1">{title}</p>
          <h3 className={`text-3xl font-bold ${color}`}>{value}</h3>
        </div>
        <div className="text-2xl bg-slate-800 p-3 rounded-xl border border-slate-700/50">
          {icon}
        </div>
      </div>
    </div>
  );
}
