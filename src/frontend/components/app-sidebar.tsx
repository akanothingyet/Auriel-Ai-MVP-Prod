"use client"

import { useState } from "react"
import Link from "next/link"
import { usePathname } from "next/navigation"
import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Badge } from "@/components/ui/badge"
import { motion } from "framer-motion"
import {
  Home,
  Upload,
  Brain,
  Scissors,
  Download,
  Settings,
  Video,
  Zap,
  Sparkles,
  Activity,
  FileVideo,
  Cpu,
  Plus,
  HelpCircle,
  ChevronLeft,
  ChevronRight
} from "lucide-react"

interface NavItem {
  title: string
  href: string
  icon: React.ReactNode
  badge?: string
  description?: string
  isNew?: boolean
}

interface NavSection {
  title: string
  items: NavItem[]
  collapsible?: boolean
}

const navigation: NavSection[] = [
  {
    title: "Main",
    items: [
      {
        title: "Dashboard",
        href: "/dashboard",
        icon: <Home className="h-4 w-4" />
      },
      {
        title: "Upload Videos",
        href: "/dashboard/upload",
        icon: <Upload className="h-4 w-4" />
      }
    ]
  },
  {
    title: "AI Processing",
    items: [
      {
        title: "AI Systems",
        href: "/ai-systems",
        icon: <Brain className="h-4 w-4" />,
        isNew: true
      },
      {
        title: "Processing Queue",
        href: "/processing",
        icon: <Activity className="h-4 w-4" />
      },
      {
        title: "System Status",
        href: "/system",
        icon: <Cpu className="h-4 w-4" />
      }
    ]
  },
  {
    title: "Video Creation",
    items: [
      {
        title: "Clip Selection",
        href: "/clips",
        icon: <Scissors className="h-4 w-4" />,
        isNew: true
      },
      {
        title: "Video Library",
        href: "/videos",
        icon: <FileVideo className="h-4 w-4" />
      },
      {
        title: "Timeline Editor",
        href: "/editor",
        icon: <Video className="h-4 w-4" />
      }
    ]
  },
  {
    title: "Export & Publishing",
    items: [
      {
        title: "Platform Export",
        href: "/export",
        icon: <Download className="h-4 w-4" />,
        isNew: true
      }
    ]
  }
]

export function AppSidebar() {
  const pathname = usePathname()
  const [isMinimized, setIsMinimized] = useState(false)

  return (
    <div className={cn(
      "fixed inset-y-0 left-0 z-50 flex flex-col bg-white border-r border-gray-200 shadow-lg transition-all duration-300",
      isMinimized ? "w-16" : "w-64"
    )}>
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-gray-200">
        {!isMinimized && (
          <div className="flex items-center space-x-2">
            <div className="w-8 h-8 bg-gradient-to-br from-pink-500 to-purple-500 rounded-lg flex items-center justify-center">
              <Sparkles className="h-4 w-4 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-gray-900">
                Auriel AI
              </h1>
              <p className="text-xs text-gray-600">Video AI Platform</p>
            </div>
          </div>
        )}
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setIsMinimized(!isMinimized)}
          className="p-2 text-gray-600 hover:bg-gray-100"
        >
          {isMinimized ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </Button>
      </div>

      {/* Quick Actions */}
      {!isMinimized && (
        <div className="p-4 border-b border-gray-200">
          <div className="grid grid-cols-2 gap-2">
            <Button size="sm" className="bg-gradient-to-r from-purple-500 to-purple-600 text-white hover:from-purple-600 hover:to-purple-700 border-0">
              <Plus className="h-3 w-3 mr-1" />
              Upload
            </Button>
            <Button size="sm" variant="outline" className="text-gray-700 border-gray-300 hover:bg-gray-50">
              <Zap className="h-3 w-3 mr-1" />
              Quick AI
            </Button>
          </div>
        </div>
      )}

      {/* Navigation */}
      <ScrollArea className="flex-1 py-4">
        <nav className="space-y-1 px-2">
          {navigation.map((section) => (
            <div key={section.title} className="space-y-1">
              {/* Section Header */}
              {!isMinimized && (
                <div className="px-2 py-1 text-xs font-semibold text-gray-600">
                  {section.title}
                </div>
              )}

              {/* Navigation Items */}
              <div className="space-y-1">
                    {section.items.map((item) => {
                      const isActive = pathname === item.href
                      return (
                        <Link key={item.href} href={item.href}>
                          <motion.div
                            whileHover={{ x: 2 }}
                            className={cn(
                              "flex items-center space-x-3 px-3 py-2 rounded-lg text-sm transition-all duration-200 relative group",
                              isActive
                                ? "bg-purple-50 text-purple-700 border border-purple-200 shadow-sm"
                                : "text-gray-700 hover:bg-gray-50 hover:text-gray-900"
                            )}
                          >
                            <div className={cn(
                              "flex items-center justify-center",
                              isActive ? "text-purple-700" : "text-gray-600"
                            )}>
                              {item.icon}
                            </div>
                            
                            {!isMinimized && (
                              <div className="flex items-center space-x-2 flex-1 min-w-0">
                                <span className="font-medium truncate">{item.title}</span>
                                {item.isNew && (
                                  <Badge variant="secondary" className="text-xs px-1 py-0 bg-green-100 text-green-700 border-0">
                                    New
                                  </Badge>
                                )}
                              </div>
                            )}

                            {/* Active Indicator */}
                            {isActive && (
                              <motion.div
                                layoutId="active-nav"
                                className="absolute left-0 top-0 bottom-0 w-1 bg-purple-500 rounded-r shadow-lg"
                                transition={{ type: "spring", bounce: 0.2, duration: 0.6 }}
                              />
                            )}
                          </motion.div>
                        </Link>
                      )
                    })}
              </div>
            </div>
          ))}
        </nav>
      </ScrollArea>

      {/* Footer */}
      <div className="border-t border-gray-200 p-4">
        {!isMinimized ? (
          <div className="space-y-2">
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-600">AI Systems</span>
              <div className="flex items-center space-x-1">
                <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse" />
                <span className="text-gray-900 font-medium">52 Active</span>
              </div>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-600">Processing</span>
              <span className="text-gray-900 font-medium">3 Jobs</span>
            </div>
            <Button className="w-full mt-2 bg-gray-100 text-gray-700 border border-gray-200 hover:bg-gray-200">
              <HelpCircle className="h-3 w-3 mr-2" />
              Help & Support
            </Button>
          </div>
        ) : (
          <div className="flex flex-col items-center space-y-2">
            <div className="w-6 h-6 bg-gray-100 rounded-full flex items-center justify-center">
              <div className="w-2 h-2 bg-green-400 rounded-full" />
            </div>
            <Button variant="ghost" size="sm" className="p-2 text-gray-600 hover:bg-gray-100">
              <HelpCircle className="h-4 w-4" />
            </Button>
          </div>
        )}
      </div>
    </div>
  )
}