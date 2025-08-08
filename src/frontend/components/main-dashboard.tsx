import * as React from "react"
import {
  LayoutDashboard,
  Upload,
  BarChart,
  Clapperboard,
  List,
  Settings,
  Cpu,
  MemoryStick,
  CpuIcon as Gpu,
  User,
  LogOut,
  Bell,
  Video,
  CheckCircle,
  XCircle,
  Power,
  PowerOff,
} from "lucide-react"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Progress } from "@/components/ui/progress"
import type { MainDashboardProps, AISystemStatus } from "@/lib/types"
import { cn } from "@/lib/utils"

const GlassmorphismCard = React.forwardRef<HTMLDivElement, React.HTMLAttributes<HTMLDivElement>>(
  ({ className, ...props }, ref) => (
    <Card
      ref={ref}
      className={cn("bg-slate-800/60 backdrop-blur-sm border border-slate-700 text-white shadow-lg", className)}
      {...props}
    />
  ),
)
GlassmorphismCard.displayName = "GlassmorphismCard"

const Sidebar = () => {
  const navItems = [
    { icon: LayoutDashboard, label: "Dashboard", active: true },
    { icon: Upload, label: "Upload" },
    { icon: BarChart, label: "Analysis" },
    { icon: Clapperboard, label: "Clips" },
    { icon: List, label: "Batch" },
    { icon: Settings, label: "Settings" },
  ]

  return (
    <aside className="hidden lg:flex flex-col w-64 bg-slate-900 text-white p-4 border-r border-slate-800">
      <div className="flex items-center gap-2 mb-8">
        <Video className="h-8 w-8 text-blue-400" />
        <h1 className="text-2xl font-bold">Auriel AI</h1>
      </div>
      <nav className="flex flex-col gap-2">
        {navItems.map((item) => (
          <Button
            key={item.label}
            variant={item.active ? "secondary" : "ghost"}
            className={cn(
              "justify-start gap-3 px-4 py-2 text-base",
              item.active && "bg-gradient-to-r from-blue-500 to-purple-500 text-white",
            )}
          >
            <item.icon className="h-5 w-5" />
            {item.label}
          </Button>
        ))}
      </nav>
    </aside>
  )
}

const Header = ({ queueDepth }: { queueDepth: number }) => (
  <header className="flex items-center justify-between p-4 text-white w-full">
    <div className="flex items-center gap-4">
      <h2 className="text-2xl font-semibold">Dashboard</h2>
      <Badge variant="outline" className="border-blue-400 text-blue-300">
        {queueDepth} jobs active
      </Badge>
    </div>
    <div className="flex items-center gap-4">
      <Button variant="ghost" size="icon">
        <Bell className="h-5 w-5" />
      </Button>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button variant="ghost" className="flex items-center gap-2">
            <Avatar className="h-8 w-8">
              <AvatarImage src="/placeholder.svg?width=32&height=32" />
              <AvatarFallback>AU</AvatarFallback>
            </Avatar>
            <span className="hidden md:inline">Auriel User</span>
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="bg-slate-800 border-slate-700 text-white">
          <DropdownMenuLabel>My Account</DropdownMenuLabel>
          <DropdownMenuSeparator className="bg-slate-700" />
          <DropdownMenuItem className="focus:bg-slate-700">
            <User className="mr-2 h-4 w-4" />
            <span>Profile</span>
          </DropdownMenuItem>
          <DropdownMenuItem className="focus:bg-slate-700">
            <Settings className="mr-2 h-4 w-4" />
            <span>Settings</span>
          </DropdownMenuItem>
          <DropdownMenuSeparator className="bg-slate-700" />
          <DropdownMenuItem className="focus:bg-red-500/20 text-red-400">
            <LogOut className="mr-2 h-4 w-4" />
            <span>Log out</span>
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  </header>
)

const AISystemStatusIcon = ({ status }: { status: AISystemStatus["status"] }) => {
  const statusConfig = {
    processing: { icon: CheckCircle, color: "text-blue-400 animate-pulse" },
    idle: { icon: Power, color: "text-green-400" },
    error: { icon: XCircle, color: "text-red-500" },
    offline: { icon: PowerOff, color: "text-slate-500" },
  }
  const { icon: Icon, color } = statusConfig[status]
  return <Icon className={cn("h-4 w-4", color)} />
}

const AISystemsStatus = ({ aiSystems }: { aiSystems: MainDashboardProps["aiSystems"] }) => (
  <GlassmorphismCard className="col-span-1 md:col-span-2 xl:col-span-3">
    <CardHeader>
      <CardTitle>AI Systems Status</CardTitle>
    </CardHeader>
    <CardContent className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
      {aiSystems.map((system) => (
        <div key={system.systemName} className="flex items-center gap-3 p-2 bg-slate-700/50 rounded-lg">
          <AISystemStatusIcon status={system.status} />
          <div className="flex-1">
            <p className="text-sm font-medium truncate" title={system.systemName}>
              {system.systemName.replace(/_/g, " ")}
            </p>
            <p className="text-xs text-slate-400 capitalize">{system.status}</p>
          </div>
        </div>
      ))}
    </CardContent>
  </GlassmorphismCard>
)

const ActiveJobs = ({ activeJobs }: { activeJobs: MainDashboardProps["activeJobs"] }) => (
  <GlassmorphismCard className="col-span-1 md:col-span-2 xl:col-span-2">
    <CardHeader>
      <CardTitle>Active Jobs Queue</CardTitle>
    </CardHeader>
    <CardContent className="space-y-4">
      {activeJobs.map((job) => (
        <div key={job.id}>
          <div className="flex justify-between items-center mb-1">
            <p className="text-sm font-medium truncate">{job.fileName}</p>
            <p className="text-sm text-slate-300">{job.progress}%</p>
          </div>
          <Progress
            value={job.progress}
            className="h-2 [&>div]:bg-gradient-to-r [&>div]:from-blue-500 [&>div]:to-purple-500"
          />
        </div>
      ))}
    </CardContent>
  </GlassmorphismCard>
)

const RecentResults = ({ recentResults }: { recentResults: MainDashboardProps["recentResults"] }) => (
  <GlassmorphismCard className="col-span-1 md:col-span-2 xl:col-span-3">
    <CardHeader>
      <CardTitle>Recent Results</CardTitle>
    </CardHeader>
    <CardContent className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {recentResults.map((result) => (
        <div key={result.id} className="relative group">
          <img
            src={result.thumbnailUrl || "/placeholder.svg"}
            alt={result.title}
            className="rounded-lg aspect-video object-cover w-full"
          />
          <div className="absolute inset-0 bg-black/40 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity flex flex-col justify-between p-3">
            <p className="text-sm font-semibold">{result.title}</p>
            <Badge className="bg-orange-500 text-white self-start">Viral Score: {result.viralScore}</Badge>
          </div>
        </div>
      ))}
    </CardContent>
  </GlassmorphismCard>
)

const SystemPerformance = ({ systemMetrics }: { systemMetrics: MainDashboardProps["systemMetrics"] }) => {
  const metrics = [
    { icon: Cpu, label: "CPU Usage", value: systemMetrics.cpu },
    { icon: Gpu, label: "GPU Usage", value: systemMetrics.gpu },
    { icon: MemoryStick, label: "Memory Usage", value: systemMetrics.memory },
  ]
  return (
    <GlassmorphismCard className="col-span-1 md:col-span-2 xl:col-span-1">
      <CardHeader>
        <CardTitle>System Performance</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {metrics.map((metric) => (
          <div key={metric.label}>
            <div className="flex items-center justify-between text-sm mb-1">
              <div className="flex items-center gap-2">
                <metric.icon className="h-4 w-4 text-slate-400" />
                <span>{metric.label}</span>
              </div>
              <span>{metric.value}%</span>
            </div>
            <Progress
              value={metric.value}
              className="h-2 [&>div]:bg-gradient-to-r [&>div]:from-blue-500 [&>div]:to-purple-500"
            />
          </div>
        ))}
      </CardContent>
    </GlassmorphismCard>
  )
}

export function MainDashboard({ activeJobs, aiSystems, systemMetrics, recentResults }: MainDashboardProps) {
  return (
    <div className="flex min-h-screen w-full">
      <Sidebar />
      <div className="flex-1 flex flex-col">
        <Header queueDepth={systemMetrics.queueDepth} />
        <main className="flex-1 p-4">
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
            <AISystemsStatus aiSystems={aiSystems} />
            <SystemPerformance systemMetrics={systemMetrics} />
            <ActiveJobs activeJobs={activeJobs} />
            <RecentResults recentResults={recentResults} />
          </div>
        </main>
      </div>
    </div>
  )
}