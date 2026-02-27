import { useEffect, useRef } from 'react'
import * as d3 from 'd3'
import { GraphData, GraphNode, GraphLink } from '../types'

interface Props {
  data: GraphData
}

const NODE_COLOR: Record<string, string> = {
  Client: '#0ea5e9',
  HousingProgram: '#10b981',
  CallSession: '#f59e0b',
  Location: '#8b5cf6',
}

const LINK_COLOR: Record<string, string> = {
  HAD_CALL: '#f59e0b',
  ELIGIBLE_FOR: '#10b981',
  APPLIED_TO: '#0ea5e9',
  LOCATED_IN: '#8b5cf6',
  SIMILAR_TO: '#6b7280',
}

export default function ReferralGraph({ data }: Props) {
  const svgRef = useRef<SVGSVGElement>(null)

  useEffect(() => {
    if (!svgRef.current || !data.nodes.length) return

    const container = svgRef.current.parentElement!
    const width = container.clientWidth || 600
    const height = container.clientHeight || 400

    d3.select(svgRef.current).selectAll('*').remove()

    const svg = d3.select(svgRef.current)
      .attr('width', width)
      .attr('height', height)

    const g = svg.append('g')

    svg.call(
      d3.zoom<SVGSVGElement, unknown>()
        .scaleExtent([0.3, 3])
        .on('zoom', (event) => g.attr('transform', event.transform))
    )

    // Arrow markers
    Object.entries(LINK_COLOR).forEach(([type, color]) => {
      svg.append('defs').append('marker')
        .attr('id', `arrow-${type}`)
        .attr('viewBox', '0 -5 10 10')
        .attr('refX', 20)
        .attr('refY', 0)
        .attr('markerWidth', 6)
        .attr('markerHeight', 6)
        .attr('orient', 'auto')
        .append('path')
        .attr('d', 'M0,-5L10,0L0,5')
        .attr('fill', color)
    })

    const simulation = d3.forceSimulation(data.nodes as any)
      .force('link', d3.forceLink(data.links).id((d: any) => d.id).distance(120))
      .force('charge', d3.forceManyBody().strength(-300))
      .force('center', d3.forceCenter(width / 2, height / 2))
      .force('collision', d3.forceCollide(40))

    const link = g.append('g')
      .selectAll('line')
      .data(data.links)
      .enter().append('line')
      .attr('stroke', (d: GraphLink) => LINK_COLOR[d.type] || '#6b7280')
      .attr('stroke-width', 1.5)
      .attr('stroke-opacity', 0.7)
      .attr('marker-end', (d: GraphLink) => `url(#arrow-${d.type})`)

    const linkLabel = g.append('g')
      .selectAll('text')
      .data(data.links)
      .enter().append('text')
      .attr('font-size', 9)
      .attr('fill', '#94a3b8')
      .attr('text-anchor', 'middle')
      .text((d: GraphLink) => d.type.replace('_', ' '))

    const node = g.append('g')
      .selectAll('g')
      .data(data.nodes)
      .enter().append('g')
      .call(
        d3.drag<SVGGElement, any>()
          .on('start', (event, d) => {
            if (!event.active) simulation.alphaTarget(0.3).restart()
            d.fx = d.x; d.fy = d.y
          })
          .on('drag', (event, d) => { d.fx = event.x; d.fy = event.y })
          .on('end', (event, d) => {
            if (!event.active) simulation.alphaTarget(0)
            d.fx = null; d.fy = null
          })
      )

    node.append('circle')
      .attr('r', (d: GraphNode) => d.label === 'Client' ? 18 : 14)
      .attr('fill', (d: GraphNode) => NODE_COLOR[d.label] || '#6b7280')
      .attr('fill-opacity', 0.9)
      .attr('stroke', '#0f172a')
      .attr('stroke-width', 2)

    node.append('text')
      .attr('text-anchor', 'middle')
      .attr('dy', 28)
      .attr('font-size', 10)
      .attr('fill', '#cbd5e1')
      .text((d: GraphNode) => {
        const name = d.properties?.name as string || d.label
        return name.length > 14 ? name.slice(0, 12) + '…' : name
      })

    // Label inside circle
    node.append('text')
      .attr('text-anchor', 'middle')
      .attr('dy', '0.35em')
      .attr('font-size', 8)
      .attr('fill', 'white')
      .attr('font-weight', 'bold')
      .text((d: GraphNode) => d.label[0])

    simulation.on('tick', () => {
      link
        .attr('x1', (d: any) => d.source.x)
        .attr('y1', (d: any) => d.source.y)
        .attr('x2', (d: any) => d.target.x)
        .attr('y2', (d: any) => d.target.y)

      linkLabel
        .attr('x', (d: any) => (d.source.x + d.target.x) / 2)
        .attr('y', (d: any) => (d.source.y + d.target.y) / 2)

      node.attr('transform', (d: any) => `translate(${d.x},${d.y})`)
    })

    // Legend
    const legend = svg.append('g').attr('transform', 'translate(12, 12)')
    Object.entries(NODE_COLOR).forEach(([label, color], i) => {
      const row = legend.append('g').attr('transform', `translate(0, ${i * 18})`)
      row.append('circle').attr('r', 5).attr('fill', color).attr('cx', 6).attr('cy', 0)
      row.append('text').attr('x', 15).attr('y', 4).attr('font-size', 10).attr('fill', '#94a3b8').text(label)
    })

    return () => simulation.stop()
  }, [data])

  if (!data.nodes.length) {
    return (
      <div className="flex items-center justify-center h-full text-slate-500 text-sm">
        No graph data yet. Run eligibility check to build the referral graph.
      </div>
    )
  }

  return <svg ref={svgRef} className="w-full h-full" />
}
