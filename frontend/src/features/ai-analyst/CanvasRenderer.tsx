import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  ExternalLink,
  AlertTriangle,
  Info,
  CheckCircle2,
  TrendingDown,
  TrendingUp
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid
} from 'recharts';
import { CanvasSpecification, CanvasComponent } from '../../types';
import { KPICard } from '../../components/KPICard';

interface CanvasRendererProps {
  canvas: CanvasSpecification;
}

const PALETTE = ['#2563eb', '#38bdf8', '#818cf8', '#a855f7', '#10b981'];

export const CanvasRenderer: React.FC<CanvasRendererProps> = ({ canvas }) => {
  const navigate = useNavigate();

  // Validate canvas components
  if (!canvas || !Array.isArray(canvas.components)) {
    return (
      <div className="p-8 text-center text-slate-400 bg-white rounded-xl border border-slate-200">
        Invalid canvas specification provided.
      </div>
    );
  }

  const renderComponent = (comp: CanvasComponent) => {
    switch (comp.type) {
      case 'kpi_card': {
        const p = comp.props;
        return (
          <KPICard
            data={{
              title: p.title || comp.title || 'Metric',
              value: p.value || p.formatted_value || '0',
              formatted_value: p.formatted_value || String(p.value || '0'),
              trend: p.trend || 'neutral',
              period_label: p.period_label || '',
              change_percentage: p.change_percentage
            }}
          />
        );
      }

      case 'insight_card': {
        const p = comp.props;
        const sev = p.severity || 'info';
        return (
          <div
            className={`p-4 rounded-xl border text-xs ${
              sev === 'high'
                ? 'bg-rose-50/80 border-rose-200 text-rose-950'
                : sev === 'warning'
                ? 'bg-amber-50/80 border-amber-200 text-amber-950'
                : 'bg-blue-50/80 border-blue-200 text-blue-950'
            }`}
          >
            <div className="flex items-center space-x-2 font-bold mb-1">
              {sev === 'high' || sev === 'warning' ? (
                <AlertTriangle className="w-4 h-4 text-amber-600" />
              ) : (
                <Info className="w-4 h-4 text-blue-600" />
              )}
              <span>{p.title || comp.title}</span>
            </div>
            <p className="leading-relaxed text-slate-700">{p.description}</p>
          </div>
        );
      }

      case 'bar_chart': {
        const p = comp.props;
        const dataKey = p.dataKey || 'value';
        const categoryKey = p.categoryKey || 'category';
        return (
          <div className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-xs">
            <h3 className="text-sm font-semibold text-slate-900 mb-2">{comp.title}</h3>
            <div className="h-52 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={p.data || []} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                  <XAxis dataKey={categoryKey} tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <YAxis
                    tick={{ fontSize: 11, fill: '#64748b' }}
                    axisLine={false}
                    tickLine={false}
                    tickFormatter={(v) => (v >= 1000 ? `$${(v / 1000).toFixed(0)}k` : `$${v}`)}
                  />
                  <Tooltip
                    formatter={(v: any) => [`$${Number(v).toLocaleString()}`, '']}
                    contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', fontSize: '11px' }}
                  />
                  <Bar dataKey={dataKey} fill="#2563eb" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        );
      }

      case 'line_chart': {
        const p = comp.props;
        const dataKey = p.dataKey || 'value';
        const xKey = p.xKey || 'period';
        return (
          <div className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-xs">
            <h3 className="text-sm font-semibold text-slate-900 mb-2">{comp.title}</h3>
            <div className="h-52 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={p.data || []} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                  <XAxis dataKey={xKey} tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', fontSize: '11px' }}
                  />
                  <Line type="monotone" dataKey={dataKey} stroke="#2563eb" strokeWidth={2.5} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        );
      }

      case 'donut_chart': {
        const p = comp.props;
        const dataKey = p.dataKey || 'value';
        const nameKey = p.nameKey || 'name';
        return (
          <div className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-xs">
            <h3 className="text-sm font-semibold text-slate-900 mb-2">{comp.title}</h3>
            <div className="h-52 w-full flex items-center justify-center">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={p.data || []}
                    cx="50%"
                    cy="50%"
                    innerRadius={45}
                    outerRadius={70}
                    dataKey={dataKey}
                    nameKey={nameKey}
                  >
                    {(p.data || []).map((_: any, idx: number) => (
                      <Cell key={`cell-${idx}`} fill={PALETTE[idx % PALETTE.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', fontSize: '11px' }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        );
      }

      case 'data_table': {
        const p = comp.props;
        const columns = p.columns || [];
        const data = p.data || [];
        return (
          <div className="bg-white rounded-xl border border-slate-200/80 shadow-xs overflow-hidden">
            {comp.title && (
              <div className="px-4 py-3 border-b border-slate-100 font-semibold text-xs text-slate-900">
                {comp.title}
              </div>
            )}
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-medium">
                  <tr>
                    {columns.map((col: any) => (
                      <th key={col.key} className="py-2.5 px-3">
                        {col.label}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.map((row: any, rIdx: number) => (
                    <tr key={rIdx} className="hover:bg-slate-50">
                      {columns.map((col: any) => (
                        <td key={col.key} className="py-2.5 px-3 text-slate-700">
                          {row[col.key]}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        );
      }

      case 'action_button': {
        const p = comp.props;
        return (
          <button
            onClick={() => p.route && navigate(p.route)}
            className={`w-full py-2.5 px-4 rounded-xl font-medium text-xs flex items-center justify-center space-x-2 transition-colors cursor-pointer ${
              p.variant === 'primary'
                ? 'bg-blue-600 hover:bg-blue-700 text-white shadow-xs'
                : 'bg-white hover:bg-slate-50 text-slate-700 border border-slate-200'
            }`}
          >
            <span>{p.label || comp.title}</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        );
      }

      case 'detail_link': {
        const p = comp.props;
        return (
          <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl flex items-center justify-between text-xs">
            <span className="text-slate-700 font-medium">{p.label || comp.title}</span>
            <button
              onClick={() => p.route && navigate(p.route)}
              className="text-blue-600 font-semibold flex items-center space-x-1 hover:underline"
            >
              <span>Inspect</span>
              <ExternalLink className="w-3 h-3" />
            </button>
          </div>
        );
      }

      default:
        return (
          <div className="p-3 bg-slate-100 rounded-lg text-xs text-slate-500">
            Unsupported canvas component: {comp.type}
          </div>
        );
    }
  };

  return (
    <div className="space-y-4">
      <div className="border-b border-slate-200 pb-2">
        <h2 className="text-lg font-bold text-slate-900 tracking-tight">{canvas.title}</h2>
        {canvas.subtitle && <p className="text-xs text-slate-500 mt-0.5">{canvas.subtitle}</p>}
      </div>

      <div className="grid grid-cols-12 gap-4">
        {canvas.components.map((comp) => {
          const colSpan = comp.layout?.colSpan || 12;
          const colClass = {
            1: 'col-span-1',
            2: 'col-span-2',
            3: 'col-span-12 sm:col-span-6 lg:col-span-3',
            4: 'col-span-12 sm:col-span-6 lg:col-span-4',
            6: 'col-span-12 lg:col-span-6',
            8: 'col-span-12 lg:col-span-8',
            12: 'col-span-12',
          }[colSpan] || 'col-span-12';

          return (
            <div key={comp.id} className={colClass}>
              {renderComponent(comp)}
            </div>
          );
        })}
      </div>
    </div>
  );
};
