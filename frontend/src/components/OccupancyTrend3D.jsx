import React, { useEffect, useRef } from 'react'
import * as echarts from 'echarts'
import 'echarts-gl'

const API = '/api'

export default function OccupancyTrend3D({ refreshKey }) {
  const chartRef = useRef(null)
  const instanceRef = useRef(null)

  useEffect(() => {
    fetch(`${API}/occupancy-trend?days=14`)
      .then(r => r.json())
      .then(d => {
        if (!d.success || !d.data?.length) return
        renderChart(d.data)
      })
      .catch(() => {})

    return () => {
      if (instanceRef.current) {
        instanceRef.current.dispose()
        instanceRef.current = null
      }
    }
  }, [refreshKey])

  const renderChart = (data) => {
    if (!chartRef.current) return
    if (instanceRef.current) instanceRef.current.dispose()

    const chart = echarts.init(chartRef.current)
    instanceRef.current = chart

    const dates = data.map(d => d.date)
    const entries = data.map(d => d.entries)
    const rates = data.map(d => d.rate)

    const maxEntry = Math.max(...entries, 1)
    const colors = rates.map(r =>
      r > 80 ? '#ef4444' : r > 50 ? '#fbbf24' : '#38bdf8'
    )

    chart.setOption({
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'item',
        backgroundColor: 'rgba(15,23,42,0.95)',
        borderColor: 'rgba(56,189,248,0.3)',
        textStyle: { color: '#e2e8f0', fontSize: 13 },
        formatter: (p) => {
          const i = p.dataIndex
          const d = data[i]
          return `<div style="font-weight:600;margin-bottom:4px">📅 ${d.date}</div>
            入场车次: <b style="color:#38bdf8">${d.entries}</b> 辆<br/>
            占用率: <b style="color:${colors[i]}">${d.rate}%</b>`
        }
      },
      grid3D: {
        viewControl: {
          alpha: 25,
          beta: 30,
          distance: 160,
          autoRotate: true,
          autoRotateSpeed: 3,
          center: [0, -5, 0],
        },
        boxWidth: 100,
        boxHeight: 15,
        boxDepth: 80,
        environment: 'auto',
        light: {
          main: { intensity: 1.5, shadow: true },
          ambient: { intensity: 0.8 },
        },
        postEffect: {
          enable: true,
          bloom: { enable: false },
          SSAO: { enable: true, radius: 2, intensity: 0.6 },
        },
      },
      xAxis3D: {
        type: 'category',
        data: dates,
        name: '',
        axisLabel: { fontSize: 10, color: '#94a3b8', interval: 0 },
        axisLine: { lineStyle: { color: 'rgba(56,189,248,0.2)' } },
        splitArea: { show: false },
      },
      yAxis3D: {
        type: 'value',
        name: '',
        min: 0,
        max: Math.ceil(maxEntry * 1.3),
        axisLabel: { fontSize: 9, color: '#64748b', formatter: '{value}' },
        axisLine: { lineStyle: { color: 'rgba(56,189,248,0.15)' } },
        splitLine: { lineStyle: { color: 'rgba(56,189,248,0.08)' } },
        splitArea: { show: false },
      },
      zAxis3D: {
        type: 'value',
        name: '',
        min: 0,
        max: 120,
        axisLabel: { fontSize: 9, color: '#64748b', formatter: '{value}%' },
        axisLine: { lineStyle: { color: 'rgba(56,189,248,0.15)' } },
        splitLine: { lineStyle: { color: 'rgba(56,189,248,0.08)' } },
        splitArea: { show: false },
      },
      series: [
        {
          type: 'bar3D',
          name: '入场车次',
          data: entries.map((v, i) => [i, v, rates[i]]),
          shading: 'realistic',
          realisticMaterial: {
            roughness: 0.3,
            metalness: 0.1,
          },
          barSize: 2.5,
          minHeight: 1,
          itemStyle: {
            color: (p) => {
              const r = rates[p.dataIndex]
              if (r > 80) return new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: '#ef4444' }, { offset: 1, color: '#dc2626' }
              ])
              if (r > 50) return new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: '#fbbf24' }, { offset: 1, color: '#f59e0b' }
              ])
              return new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: '#38bdf8' }, { offset: 1, color: '#0284c7' }
              ])
            },
            borderWidth: 0.3,
            borderColor: 'rgba(255,255,255,0.15)',
          },
          emphasis: {
            itemStyle: { borderWidth: 1, borderColor: '#fff' },
            label: {
              show: true,
              formatter: (p) => {
                const i = p.dataIndex
                return `${entries[i]}辆\n${rates[i]}%`
              },
              fontSize: 11,
              color: '#fff',
              fontWeight: 'bold',
              backgroundColor: 'rgba(0,0,0,0.6)',
              padding: [4, 8],
              borderRadius: 6,
            },
          },
        },
        {
          type: 'scatter3D',
          name: '占用率标签',
          data: entries.map((v, i) => [i, v + maxEntry * 0.05, rates[i]]),
          symbolSize: 0,
          label: {
            show: true,
            formatter: (p) => {
              const r = rates[p.dataIndex]
              return `${r}%`
            },
            fontSize: 9,
            color: (p) => {
              const r = rates[p.dataIndex]
              return r > 80 ? '#fca5a5' : r > 50 ? '#fde68a' : '#7dd3fc'
            },
            fontWeight: 'bold',
            distance: 2,
          },
        },
      ],
    })

    chart.on('click', () => {})
    window.addEventListener('resize', () => chart.resize())
  }

  return (
    <div className="glass-card" style={{ padding: '16px 20px 8px', position: 'relative' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
        <div style={{ fontWeight: 600, fontSize: '0.95rem' }}>每日占用率趋势</div>
        <div style={{ display: 'flex', gap: 12, fontSize: 11, color: 'var(--text-muted)' }}>
          <span><span style={{ display: 'inline-block', width: 10, height: 10, borderRadius: 2, background: '#38bdf8', marginRight: 4 }} />低占用</span>
          <span><span style={{ display: 'inline-block', width: 10, height: 10, borderRadius: 2, background: '#fbbf24', marginRight: 4 }} />中等</span>
          <span><span style={{ display: 'inline-block', width: 10, height: 10, borderRadius: 2, background: '#ef4444', marginRight: 4 }} />拥挤</span>
        </div>
      </div>
      <div ref={chartRef} style={{ width: '100%', height: 360 }} />
    </div>
  )
}
