"use client"

import type React from "react"
import { AppSidebar } from "@/components/app-sidebar"
import { Header } from "@/components/header"

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <div className="min-h-screen bg-gray-50">
      <AppSidebar />
      <div className="flex flex-col sm:pl-64 w-full min-h-screen transition-all duration-300">
        <Header />
        <main className="flex-1 p-4 sm:px-6 sm:py-6 bg-gray-50">
          {children}
        </main>
      </div>
    </div>
  )
}