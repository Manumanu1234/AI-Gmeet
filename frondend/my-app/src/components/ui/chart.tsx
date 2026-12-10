import * as React from "react"
import { ResponsiveContainer, Tooltip } from "recharts"

export type ChartConfig = Record<string, {
  label?: React.ReactNode
  color?: string
}>

export function ChartContainer({
  config,
  children,
  className,
  ...props
}: React.ComponentProps<"div"> & {
  config: ChartConfig
  children: React.ReactNode
}) {
  const style = Object.fromEntries(
    Object.entries(config)
      .filter(([, value]) => value.color)
      .map(([key, value]) => [`--color-${key}`, value.color]),
  ) as React.CSSProperties

  return (
    <div className={className} style={style} {...props}>
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        {children}
      </ResponsiveContainer>
    </div>
  )
}

export const ChartTooltip = Tooltip

export function ChartTooltipContent({
  active,
  payload,
  label,
}: {
  active?: boolean
  payload?: Array<{ dataKey?: string | number; name?: string | number; value?: string | number; color?: string }>
  label?: string | number
}) {
  if (!active || !payload?.length) return null

  return (
    <div className="overview-chart-tooltip">
      {label !== undefined && <strong>{label}</strong>}
      {payload.map((item) => (
        <span key={String(item.dataKey)}>
          <i style={{ background: item.color }} />
          {item.name}: {item.value}
        </span>
      ))}
    </div>
  )
}
