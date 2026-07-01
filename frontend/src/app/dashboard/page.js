"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Sidebar from "@/components/Sidebar";
import { getDashboardData, getToken } from "@/lib/api";
import { PieChart, Pie, Cell, Tooltip as RechartsTooltip, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid } from "recharts";

export default function DashboardPage() {
  const router = useRouter();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }

    getDashboardData()
      .then((res) => {
        setData(res);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, [router]);

  const COLORS = ['#10b981', '#f59e0b', '#ef4444', '#3b82f6'];

  const dummyChartData = [
    { name: 'À jour', value: 400 },
    { name: 'En retard', value: data?.kpis?.overdue || 0 },
    { name: 'En cours', value: 300 }
  ];

  return (
    <div className="app-layout">
      <Sidebar />
      <main className="dashboard-container">
        <div className="dashboard-header">
          <h1>Tableau de Bord</h1>
          <p>Supervision de votre parc immobilier QareData</p>
        </div>

        {loading ? (
          <div style={{ color: "var(--text-muted)" }}>Chargement des données...</div>
        ) : error ? (
          <div style={{ color: "var(--danger)" }}>Erreur: {error}</div>
        ) : (
          <>
            <div className="kpi-grid">
              <div className="kpi-card">
                <div className="kpi-icon">🏢</div>
                <div className="kpi-content">
                  <h3>Copropriétés</h3>
                  <div className="kpi-value">{data.kpis.buildings}</div>
                </div>
              </div>
              <div className="kpi-card">
                <div className="kpi-icon">🔧</div>
                <div className="kpi-content">
                  <h3>Équipements</h3>
                  <div className="kpi-value">{data.kpis.equipments}</div>
                </div>
              </div>
              <div className="kpi-card" style={{ borderColor: data.kpis.overdue > 0 ? "rgba(239, 68, 68, 0.5)" : "var(--border)" }}>
                <div className="kpi-icon" style={{ color: data.kpis.overdue > 0 ? "var(--danger)" : "inherit" }}>⚠️</div>
                <div className="kpi-content">
                  <h3 style={{ color: data.kpis.overdue > 0 ? "var(--danger)" : "var(--text-secondary)" }}>Maintenances en retard</h3>
                  <div className="kpi-value">{data.kpis.overdue}</div>
                </div>
              </div>
            </div>

            <div className="dashboard-sections">
              {/* Alert Widget */}
              <div className="dashboard-panel">
                <h2>🚨 Synthèse des Alertes Critiques</h2>
                {data.alerts.length === 0 ? (
                  <p style={{ color: "var(--text-muted)" }}>Aucune alerte critique pour le moment.</p>
                ) : (
                  <div className="alert-widget-list">
                    {data.alerts.map((alert, idx) => (
                      <div key={idx} className="alert-widget-item">
                        <h4>{alert.type}</h4>
                        <p>{alert.message}</p>
                        {alert.date && <small style={{ color: "var(--text-muted)" }}>Date prévue : {new Date(alert.date).toLocaleDateString("fr-FR")}</small>}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Graphic Visualization */}
              <div className="dashboard-panel">
                <h2>📊 Répartition des Maintenances</h2>
                <div style={{ width: "100%", height: 300 }}>
                  <ResponsiveContainer>
                    <PieChart>
                      <Pie
                        data={dummyChartData}
                        cx="50%"
                        cy="50%"
                        innerRadius={60}
                        outerRadius={100}
                        paddingAngle={5}
                        dataKey="value"
                      >
                        {dummyChartData.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                        ))}
                      </Pie>
                      <RechartsTooltip 
                        contentStyle={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: "8px" }}
                        itemStyle={{ color: "var(--text-primary)" }}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </>
        )}
      </main>
    </div>
  );
}
