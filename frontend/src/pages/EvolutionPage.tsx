import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { EvolutionDay } from '../api'
import { ErrorMessage, Loading } from '../components/ui'
import { formatMl, formatNumber } from '../format'
import { useEvolution } from '../queries'
import { useChild } from '../hooks'

// Small multiples: each measure gets its own chart and its own reference line,
// because intake (~1500 ml) would flatten bladder volumes (~250 ml) on a shared axis.

type Metric = keyof Pick<EvolutionDay, 'nocturnal_urine_ml' | 'max_voided_ml' | 'total_intake_ml'>

const charts: {
  key: Metric
  title: string
  color: string
  reference: (d: EvolutionDay[]) => { y: number; label: string } | null
}[] = [
  {
    key: 'nocturnal_urine_ml',
    title: 'Nachtelijke diurese',
    color: '#17324d',
    reference: (d) => (d[0]?.ebc_ml ? { y: d[0].ebc_ml, label: `EBC ${d[0].ebc_ml} ml` } : null),
  },
  {
    key: 'max_voided_ml',
    title: 'Grootste plas (MVV)',
    color: '#a87400', // darker straw: enough contrast for a thin line on paper
    reference: (d) => (d[0]?.ebc_ml ? { y: d[0].ebc_ml, label: `EBC ${d[0].ebc_ml} ml` } : null),
  },
  {
    key: 'total_intake_ml',
    title: 'Vochtinname',
    color: '#127c82',
    reference: () => ({ y: 1500, label: '1,5 l' }),
  },
]

const rows: { label: string; value: (d: EvolutionDay) => string }[] = [
  { label: 'Nachtelijke diurese', value: (d) => formatMl(d.nocturnal_urine_ml) },
  { label: 'MVV', value: (d) => formatMl(d.max_voided_ml) },
  { label: 'GVV', value: (d) => formatMl(d.avg_voided_ml) },
  { label: 'Totaal geplast', value: (d) => formatMl(d.total_voided_ml) },
  { label: 'Naar het toilet', value: (d) => String(d.void_count) },
  { label: 'Urineverlies overdag', value: (d) => String(d.day_wet_count) },
  { label: 'Vochtinname', value: (d) => formatMl(d.total_intake_ml) },
]

export function EvolutionPage() {
  const { enrollment } = useChild()
  const evolution = useEvolution(enrollment.id)

  if (evolution.isPending) return <Loading />
  if (evolution.isError) return <ErrorMessage error={evolution.error} />
  const data = evolution.data

  return (
    <>
      <div className="grid gap-8 sm:grid-cols-2">
        {charts.map((chart) => (
          <MetricChart
            key={chart.key}
            data={data}
            metric={chart.key}
            title={chart.title}
            color={chart.color}
            reference={chart.reference(data)}
          />
        ))}
      </div>

      <h2 className="mt-10 mb-2 text-lg font-bold">Per dag</h2>
      <div className="-mx-4 overflow-x-auto px-4">
        <table className="w-full min-w-max text-right">
          <thead>
            <tr className="border-line border-b">
              <th className="py-2 pr-4 text-left font-semibold">Waarde</th>
              {data.map((d) => (
                <th key={d.date} scope="col" className="px-2 py-2 font-semibold">
                  Dag {d.day_number}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-line divide-y">
            {rows.map((row) => (
              <tr key={row.label}>
                <th scope="row" className="text-muted py-2 pr-4 text-left font-normal">
                  {row.label}
                </th>
                {data.map((d) => (
                  <td key={d.date} className="px-2 py-2 whitespace-nowrap">
                    {d.has_data ? row.value(d) : '–'}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}

function MetricChart({
  data,
  metric,
  title,
  color,
  reference,
}: {
  data: EvolutionDay[]
  metric: Metric
  title: string
  color: string
  reference: { y: number; label: string } | null
}) {
  // Days without any entries stay blank rather than plotting a misleading zero.
  const points = data.map((d) => ({ day: d.day_number, value: d.has_data ? d[metric] : null }))
  const max = Math.max(reference?.y ?? 0, ...points.map((p) => p.value ?? 0))
  // Round ticks: steps of 100 ml for bladder volumes, 500 ml for intake.
  const step = max > 1000 ? 500 : 100
  const top = Math.max(Math.ceil((max * 1.1) / step) * step, step)
  const ticks = Array.from({ length: top / step + 1 }, (_, i) => i * step)

  return (
    <figure>
      <figcaption className="mb-2 font-semibold">{title}, in ml</figcaption>
      <div className="h-44">
        <ResponsiveContainer>
          <LineChart data={points} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} stroke="#d3dedc" />
            <XAxis
              dataKey="day"
              tickFormatter={(d) => `Dag ${d}`}
              tick={{ fill: '#5e7180', fontSize: 12 }}
              axisLine={{ stroke: '#d3dedc' }}
              tickLine={false}
            />
            <YAxis
              width={44}
              domain={[0, top]}
              ticks={ticks}
              tick={{ fill: '#5e7180', fontSize: 12 }}
              axisLine={false}
              tickLine={false}
            />
            {reference && (
              <ReferenceLine
                y={reference.y}
                stroke="#5e7180"
                strokeDasharray="4 4"
                label={{
                  value: reference.label,
                  position: 'insideTopRight',
                  fill: '#5e7180',
                  fontSize: 12,
                }}
              />
            )}
            <Tooltip
              formatter={(value) => [`${formatNumber(Number(value))} ml`, title]}
              labelFormatter={(d) => `Dag ${d}`}
              contentStyle={{ borderRadius: 8, borderColor: '#d3dedc', color: '#17324d' }}
            />
            <Line
              dataKey="value"
              stroke={color}
              strokeWidth={2}
              dot={{ r: 4, fill: color, stroke: '#f4f7f6', strokeWidth: 2 }}
              activeDot={{ r: 6 }}
              connectNulls={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </figure>
  )
}
