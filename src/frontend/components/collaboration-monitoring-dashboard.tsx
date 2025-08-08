import * as React from "react"
import { useState, useEffect } from "react"
import {
  Activity,
  Users,
  Clock,
  TrendingUp,
  TrendingDown,
  Server,
  Wifi,
  WifiOff,
  AlertTriangle,
  CheckCircle,
  BarChart3,
  PieChart,
  RefreshCw,
  Settings,
  Download,
  Eye,
  MessageSquare,
  Video,
  Brain,
  Zap
} from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { LineChart, Line, AreaChart, Area, BarChart, Bar, PieChart as PieChartComponent, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { cn } from "@/lib/utils"

interface CollaborationMetrics {
  realTimeStats: {
    connectedUsers: number
    activeCollaborations: number
    messagesPerMinute: number
    videoSyncSessions: number
    annotationsCreated: number
    systemHealth: 'healthy' | 'warning' | 'critical'
  }
  performance: {
    averageLatency: number
    messageDeliveryRate: number
    connectionStability: number
    resourceUsage: {
      cpu: number
      memory: number
      bandwidth: number
    }
  }
  userActivity: {
    totalUsers: number
    onlineUsers: number
    trainingSessions: number
    collaborationScore: number
    engagementRate: number
  }
  systemResources: {
    websocketConnections: number
    redisOperations: number
    databaseQueries: number
    storageUsed: number
  }
}

interface UserActivityData {
  timestamp: string
  activeUsers: number
  collaborations: number
  annotations: number
  messages: number
}

interface PerformanceData {
  timestamp: string
  latency: number
  throughput: number
  errors: number
  cpuUsage: number
  memoryUsage: number
}

const mockMetrics: CollaborationMetrics = {
  realTimeStats: {
    connectedUsers: 23,
    activeCollaborations: 7,
    messagesPerMinute: 127,
    videoSyncSessions: 4,
    annotationsCreated: 89,
    systemHealth: 'healthy'
  },
  performance: {
    averageLatency: 45,
    messageDeliveryRate: 99.7,
    connectionStability: 98.2,
    resourceUsage: {
      cpu: 34,
      memory: 67,
      bandwidth: 23
    }
  },
  userActivity: {
    totalUsers: 156,
    onlineUsers: 23,
    trainingSessions: 12,
    collaborationScore: 87,
    engagementRate: 76
  },
  systemResources: {
    websocketConnections: 23,
    redisOperations: 1247,
    databaseQueries: 456,
    storageUsed: 1.2
  }
}

const mockActivityData: UserActivityData[] = [
  { timestamp: '00:00', activeUsers: 15, collaborations: 3, annotations: 12, messages: 45 },
  { timestamp: '04:00', activeUsers: 8, collaborations: 1, annotations: 3, messages: 15 },
  { timestamp: '08:00', activeUsers: 25, collaborations: 6, annotations: 34, messages: 89 },
  { timestamp: '12:00', activeUsers: 32, collaborations: 8, annotations: 67, messages: 156 },
  { timestamp: '16:00', activeUsers: 28, collaborations: 7, annotations: 45, messages: 123 },
  { timestamp: '20:00', activeUsers: 19, collaborations: 4, annotations: 23, messages: 67 },
]

const mockPerformanceData: PerformanceData[] = [
  { timestamp: '00:00', latency: 42, throughput: 234, errors: 0, cpuUsage: 23, memoryUsage: 45 },
  { timestamp: '04:00', latency: 38, throughput: 189, errors: 1, cpuUsage: 18, memoryUsage: 38 },
  { timestamp: '08:00', latency: 51, throughput: 456, errors: 2, cpuUsage: 45, memoryUsage: 67 },
  { timestamp: '12:00', latency: 47, throughput: 589, errors: 1, cpuUsage: 52, memoryUsage: 72 },
  { timestamp: '16:00', latency: 44, throughput: 445, errors: 0, cpuUsage: 38, memoryUsage: 58 },
  { timestamp: '20:00', latency: 39, throughput: 334, errors: 1, cpuUsage: 29, memoryUsage: 47 },
]

const MetricCard = ({ 
  title, 
  value, 
  unit, 
  trend, 
  icon: Icon, 
  status = 'neutral',
  description 
}: {
  title: string
  value: number | string
  unit?: string
  trend?: number
  icon: React.ElementType
  status?: 'good' | 'warning' | 'critical' | 'neutral'
  description?: string
}) => {
  const getStatusColor = () => {
    switch (status) {
      case 'good':
        return 'text-green-600 bg-green-50 border-green-200'
      case 'warning':
        return 'text-yellow-600 bg-yellow-50 border-yellow-200'
      case 'critical':
        return 'text-red-600 bg-red-50 border-red-200'
      default:
        return 'text-blue-600 bg-blue-50 border-blue-200'
    }
  }

  return (
    <Card className={cn("transition-all duration-200 hover:shadow-md", getStatusColor())}>
      <CardContent className="p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-white/50">
              <Icon className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-medium text-gray-600">{title}</p>
              <div className="flex items-baseline gap-1">
                <span className="text-2xl font-bold">
                  {typeof value === 'number' ? value.toLocaleString() : value}
                </span>
                {unit && <span className="text-sm text-gray-500">{unit}</span>}
              </div>
              {description && (
                <p className="text-xs text-gray-500 mt-1">{description}</p>
              )}
            </div>
          </div>
          
          {trend !== undefined && (
            <div className={cn(
              "flex items-center gap-1 text-sm",
              trend > 0 ? "text-green-600" : trend < 0 ? "text-red-600" : "text-gray-500"
            )}>
              {trend > 0 ? (
                <TrendingUp className="h-4 w-4" />
              ) : trend < 0 ? (
                <TrendingDown className="h-4 w-4" />
              ) : null}
              <span>{Math.abs(trend)}%</span>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  )
}

const SystemHealthIndicator = ({ health }: { health: 'healthy' | 'warning' | 'critical' }) => {
  const getHealthConfig = () => {
    switch (health) {
      case 'healthy':
        return {
          icon: CheckCircle,
          color: 'text-green-600',
          bg: 'bg-green-100',
          label: 'System Healthy',
          description: 'All systems operating normally'
        }
      case 'warning':
        return {
          icon: AlertTriangle,
          color: 'text-yellow-600',
          bg: 'bg-yellow-100',
          label: 'System Warning',
          description: 'Some performance degradation detected'
        }
      case 'critical':
        return {
          icon: AlertTriangle,
          color: 'text-red-600',
          bg: 'bg-red-100',
          label: 'System Critical',
          description: 'Immediate attention required'
        }
    }
  }

  const config = getHealthConfig()
  const Icon = config.icon

  return (
    <div className={cn("flex items-center gap-3 p-4 rounded-lg", config.bg)}>
      <Icon className={cn("h-6 w-6", config.color)} />
      <div>
        <h4 className={cn("font-semibold", config.color)}>{config.label}</h4>
        <p className="text-sm text-gray-600">{config.description}</p>
      </div>
    </div>
  )
}

const ConnectionStatusGrid = ({ metrics }: { metrics: CollaborationMetrics }) => {
  const connections = [
    {
      service: 'WebSocket Server',
      status: 'online',
      connections: metrics.systemResources.websocketConnections,
      uptime: '99.9%'
    },
    {
      service: 'Redis Cluster',
      status: 'online',
      connections: metrics.systemResources.redisOperations,
      uptime: '99.7%'
    },
    {
      service: 'Database Pool',
      status: 'online',
      connections: metrics.systemResources.databaseQueries,
      uptime: '99.8%'
    },
    {
      service: 'File Storage',
      status: 'online',
      connections: Math.floor(metrics.systemResources.storageUsed * 100),
      uptime: '99.9%'
    }
  ]

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      {connections.map((conn, index) => (
        <Card key={index}>
          <CardContent className="p-4">
            <div className="flex items-center justify-between mb-2">
              <h4 className="font-medium text-sm">{conn.service}</h4>
              <div className="flex items-center gap-1">
                {conn.status === 'online' ? (
                  <Wifi className="h-4 w-4 text-green-500" />
                ) : (
                  <WifiOff className="h-4 w-4 text-red-500" />
                )}
                <span className={cn(
                  "text-xs",
                  conn.status === 'online' ? "text-green-600" : "text-red-600"
                )}>
                  {conn.status}
                </span>
              </div>
            </div>
            
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-gray-500">Active</span>
                <span className="font-medium">{conn.connections}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-500">Uptime</span>
                <span className="font-medium">{conn.uptime}</span>
              </div>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  )
}

interface CollaborationMonitoringDashboardProps {
  className?: string
  refreshInterval?: number
}

export function CollaborationMonitoringDashboard({ 
  className, 
  refreshInterval = 30000 
}: CollaborationMonitoringDashboardProps) {
  const [metrics, setMetrics] = useState<CollaborationMetrics>(mockMetrics)
  const [isRefreshing, setIsRefreshing] = useState(false)
  const [lastUpdate, setLastUpdate] = useState(new Date())

  // Simulate real-time updates
  useEffect(() => {
    const interval = setInterval(() => {
      setMetrics(prev => ({
        ...prev,
        realTimeStats: {
          ...prev.realTimeStats,
          connectedUsers: prev.realTimeStats.connectedUsers + Math.floor(Math.random() * 6) - 3,
          messagesPerMinute: prev.realTimeStats.messagesPerMinute + Math.floor(Math.random() * 20) - 10,
          annotationsCreated: prev.realTimeStats.annotationsCreated + Math.floor(Math.random() * 3)
        }
      }))
      setLastUpdate(new Date())
    }, refreshInterval)

    return () => clearInterval(interval)
  }, [refreshInterval])

  const handleRefresh = async () => {
    setIsRefreshing(true)
    // Simulate API call
    await new Promise(resolve => setTimeout(resolve, 1000))
    setLastUpdate(new Date())
    setIsRefreshing(false)
  }

  const handleExportData = () => {
    const data = {
      metrics,
      timestamp: new Date().toISOString(),
      activityData: mockActivityData,
      performanceData: mockPerformanceData
    }
    
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `collaboration-metrics-${Date.now()}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className={cn("space-y-6", className)}>
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Collaboration Monitoring</h1>
          <p className="text-gray-600">
            Real-time performance and user activity monitoring for team collaboration systems
          </p>
        </div>
        
        <div className="flex items-center gap-4">
          <div className="text-right">
            <div className="text-sm text-gray-500">Last Updated</div>
            <div className="font-medium">{lastUpdate.toLocaleTimeString()}</div>
          </div>
          
          <Button onClick={handleRefresh} disabled={isRefreshing} variant="outline">
            <RefreshCw className={cn("h-4 w-4 mr-2", isRefreshing && "animate-spin")} />
            Refresh
          </Button>
          
          <Button onClick={handleExportData} variant="outline">
            <Download className="h-4 w-4 mr-2" />
            Export
          </Button>
        </div>
      </div>

      {/* System Health */}
      <SystemHealthIndicator health={metrics.realTimeStats.systemHealth} />

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Connected Users"
          value={metrics.realTimeStats.connectedUsers}
          trend={8}
          icon={Users}
          status="good"
          description="Currently active in collaboration"
        />
        
        <MetricCard
          title="Active Collaborations"
          value={metrics.realTimeStats.activeCollaborations}
          trend={12}
          icon={Video}
          status="good"
          description="Live video/training sessions"
        />
        
        <MetricCard
          title="Messages/Min"
          value={metrics.realTimeStats.messagesPerMinute}
          trend={-3}
          icon={MessageSquare}
          status="neutral"
          description="Real-time communication rate"
        />
        
        <MetricCard
          title="Avg Latency"
          value={metrics.performance.averageLatency}
          unit="ms"
          trend={-5}
          icon={Zap}
          status="good"
          description="Message delivery time"
        />
      </div>

      {/* Performance Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <MetricCard
          title="Connection Stability"
          value={metrics.performance.connectionStability}
          unit="%"
          trend={2}
          icon={Wifi}
          status="good"
          description="WebSocket connection uptime"
        />
        
        <MetricCard
          title="Message Delivery"
          value={metrics.performance.messageDeliveryRate}
          unit="%"
          trend={0}
          icon={CheckCircle}
          status="good"
          description="Successful message delivery rate"
        />
        
        <MetricCard
          title="Collaboration Score"
          value={metrics.userActivity.collaborationScore}
          unit="/100"
          trend={4}
          icon={TrendingUp}
          status="good"
          description="Overall team engagement"
        />
      </div>

      {/* Detailed Analytics */}
      <Tabs defaultValue="activity" className="space-y-4">
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="activity">User Activity</TabsTrigger>
          <TabsTrigger value="performance">Performance</TabsTrigger>
          <TabsTrigger value="resources">Resources</TabsTrigger>
          <TabsTrigger value="connections">Connections</TabsTrigger>
        </TabsList>

        <TabsContent value="activity" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Activity className="h-5 w-5" />
                User Activity Over Time
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={300}>
                <AreaChart data={mockActivityData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="timestamp" />
                  <YAxis />
                  <Tooltip />
                  <Area type="monotone" dataKey="activeUsers" stackId="1" stroke="#3B82F6" fill="#3B82F6" fillOpacity={0.6} />
                  <Area type="monotone" dataKey="collaborations" stackId="1" stroke="#10B981" fill="#10B981" fillOpacity={0.6} />
                  <Area type="monotone" dataKey="annotations" stackId="1" stroke="#F59E0B" fill="#F59E0B" fillOpacity={0.6} />
                </AreaChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Card>
              <CardHeader>
                <CardTitle>User Distribution</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex justify-between items-center">
                    <span>Online Users</span>
                    <div className="flex items-center gap-2">
                      <div className="w-24 bg-gray-200 rounded-full h-2">
                        <div 
                          className="bg-green-500 h-2 rounded-full" 
                          style={{ width: `${(metrics.userActivity.onlineUsers / metrics.userActivity.totalUsers) * 100}%` }}
                        />
                      </div>
                      <span className="text-sm font-medium">
                        {metrics.userActivity.onlineUsers}/{metrics.userActivity.totalUsers}
                      </span>
                    </div>
                  </div>
                  
                  <div className="flex justify-between items-center">
                    <span>In Training</span>
                    <div className="flex items-center gap-2">
                      <div className="w-24 bg-gray-200 rounded-full h-2">
                        <div 
                          className="bg-blue-500 h-2 rounded-full" 
                          style={{ width: `${(metrics.userActivity.trainingSessions / metrics.userActivity.onlineUsers) * 100}%` }}
                        />
                      </div>
                      <span className="text-sm font-medium">
                        {metrics.userActivity.trainingSessions}
                      </span>
                    </div>
                  </div>
                  
                  <div className="flex justify-between items-center">
                    <span>Engagement Rate</span>
                    <div className="flex items-center gap-2">
                      <div className="w-24 bg-gray-200 rounded-full h-2">
                        <div 
                          className="bg-purple-500 h-2 rounded-full" 
                          style={{ width: `${metrics.userActivity.engagementRate}%` }}
                        />
                      </div>
                      <span className="text-sm font-medium">
                        {metrics.userActivity.engagementRate}%
                      </span>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Activity Breakdown</CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={200}>
                  <PieChartComponent>
                    <PieChartComponent data={[
                      { name: 'Video Review', value: 35, fill: '#3B82F6' },
                      { name: 'Training', value: 25, fill: '#10B981' },
                      { name: 'Annotations', value: 20, fill: '#F59E0B' },
                      { name: 'Messaging', value: 20, fill: '#8B5CF6' }
                    ]}>
                      {[
                        { name: 'Video Review', value: 35, fill: '#3B82F6' },
                        { name: 'Training', value: 25, fill: '#10B981' },
                        { name: 'Annotations', value: 20, fill: '#F59E0B' },
                        { name: 'Messaging', value: 20, fill: '#8B5CF6' }
                      ].map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.fill} />
                      ))}
                    </PieChartComponent>
                    <Tooltip />
                  </PieChartComponent>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="performance" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <BarChart3 className="h-5 w-5" />
                System Performance Metrics
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={mockPerformanceData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="timestamp" />
                  <YAxis />
                  <Tooltip />
                  <Line type="monotone" dataKey="latency" stroke="#EF4444" strokeWidth={2} name="Latency (ms)" />
                  <Line type="monotone" dataKey="throughput" stroke="#10B981" strokeWidth={2} name="Throughput" />
                  <Line type="monotone" dataKey="errors" stroke="#F59E0B" strokeWidth={2} name="Errors" />
                </LineChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card>
              <CardHeader>
                <CardTitle>Resource Usage</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <div className="flex justify-between text-sm mb-1">
                    <span>CPU Usage</span>
                    <span>{metrics.performance.resourceUsage.cpu}%</span>
                  </div>
                  <Progress value={metrics.performance.resourceUsage.cpu} />
                </div>
                
                <div>
                  <div className="flex justify-between text-sm mb-1">
                    <span>Memory Usage</span>
                    <span>{metrics.performance.resourceUsage.memory}%</span>
                  </div>
                  <Progress value={metrics.performance.resourceUsage.memory} />
                </div>
                
                <div>
                  <div className="flex justify-between text-sm mb-1">
                    <span>Bandwidth</span>
                    <span>{metrics.performance.resourceUsage.bandwidth}%</span>
                  </div>
                  <Progress value={metrics.performance.resourceUsage.bandwidth} />
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Response Times</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex justify-between items-center">
                    <span className="text-sm">WebSocket</span>
                    <Badge variant="secondary">{metrics.performance.averageLatency}ms</Badge>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">Database</span>
                    <Badge variant="secondary">23ms</Badge>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">Redis</span>
                    <Badge variant="secondary">8ms</Badge>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">Storage</span>
                    <Badge variant="secondary">156ms</Badge>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Quality Metrics</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex justify-between items-center">
                    <span className="text-sm">Message Delivery</span>
                    <Badge variant="secondary">{metrics.performance.messageDeliveryRate}%</Badge>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">Connection Uptime</span>
                    <Badge variant="secondary">{metrics.performance.connectionStability}%</Badge>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">Error Rate</span>
                    <Badge variant="secondary">0.3%</Badge>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">Sync Accuracy</span>
                    <Badge variant="secondary">99.1%</Badge>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="resources" className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <MetricCard
              title="WebSocket Connections"
              value={metrics.systemResources.websocketConnections}
              icon={Server}
              status="good"
              description="Active real-time connections"
            />
            
            <MetricCard
              title="Redis Operations"
              value={metrics.systemResources.redisOperations}
              unit="/min"
              icon={Activity}
              status="good"
              description="Cache operations per minute"
            />
            
            <MetricCard
              title="Database Queries"
              value={metrics.systemResources.databaseQueries}
              unit="/min"
              icon={Server}
              status="good"
              description="Database queries per minute"
            />
            
            <MetricCard
              title="Storage Used"
              value={metrics.systemResources.storageUsed}
              unit="GB"
              icon={Activity}
              status="good"
              description="Total storage consumption"
            />
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Resource Allocation</CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={[
                  { service: 'WebSocket', cpu: 34, memory: 45, network: 67 },
                  { service: 'Redis', cpu: 23, memory: 78, network: 34 },
                  { service: 'Database', cpu: 45, memory: 56, network: 23 },
                  { service: 'Storage', cpu: 12, memory: 34, network: 89 }
                ]}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="service" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="cpu" fill="#3B82F6" name="CPU %" />
                  <Bar dataKey="memory" fill="#10B981" name="Memory %" />
                  <Bar dataKey="network" fill="#F59E0B" name="Network %" />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="connections" className="space-y-4">
          <ConnectionStatusGrid metrics={metrics} />
          
          <Card>
            <CardHeader>
              <CardTitle>Connection Health</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <h4 className="font-semibold mb-3">Active Connections</h4>
                  <div className="space-y-2">
                    <div className="flex justify-between">
                      <span>WebSocket Clients</span>
                      <span className="font-medium">{metrics.systemResources.websocketConnections}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Database Pool</span>
                      <span className="font-medium">45/50</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Redis Connections</span>
                      <span className="font-medium">12/20</span>
                    </div>
                    <div className="flex justify-between">
                      <span>File Storage</span>
                      <span className="font-medium">8/10</span>
                    </div>
                  </div>
                </div>
                
                <div>
                  <h4 className="font-semibold mb-3">Connection Quality</h4>
                  <div className="space-y-3">
                    <div>
                      <div className="flex justify-between text-sm mb-1">
                        <span>Average Latency</span>
                        <span>{metrics.performance.averageLatency}ms</span>
                      </div>
                      <Progress value={100 - metrics.performance.averageLatency} />
                    </div>
                    
                    <div>
                      <div className="flex justify-between text-sm mb-1">
                        <span>Connection Stability</span>
                        <span>{metrics.performance.connectionStability}%</span>
                      </div>
                      <Progress value={metrics.performance.connectionStability} />
                    </div>
                    
                    <div>
                      <div className="flex justify-between text-sm mb-1">
                        <span>Message Delivery Rate</span>
                        <span>{metrics.performance.messageDeliveryRate}%</span>
                      </div>
                      <Progress value={metrics.performance.messageDeliveryRate} />
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}