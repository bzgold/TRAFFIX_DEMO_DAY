'use client'

import { useState } from 'react'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import ChatInterface from '@/components/chat/ChatInterface'
import Dashboard from '@/components/dashboard/Dashboard'
import MapView from '@/components/map/MapView'
import Header from '@/components/layout/Header'
import { TrafficLightIcon, ChartBarIcon, MapIcon } from 'lucide-react'

export default function Home() {
  const [region, setRegion] = useState<'Virginia' | 'District of Columbia'>('Virginia')
  const [darkMode, setDarkMode] = useState(false)

  return (
    <div className={`min-h-screen ${darkMode ? 'dark bg-gray-900' : 'bg-gray-50'}`}>
      <Header 
        region={region} 
        setRegion={setRegion}
        darkMode={darkMode}
        setDarkMode={setDarkMode}
      />
      
      <main className="container mx-auto px-4 py-8">
        <div className="text-center mb-8">
          <h1 className={`text-5xl font-bold mb-4 ${darkMode ? 'text-white' : 'text-blue-900'}`}>
            🚦 TRAFFIX
          </h1>
          <p className={`text-xl ${darkMode ? 'text-gray-300' : 'text-gray-600'}`}>
            The Traffic Insight Agent for DC & Virginia
          </p>
        </div>

        <Tabs defaultValue="chat" className="w-full">
          <TabsList className="grid w-full grid-cols-3 max-w-2xl mx-auto mb-8">
            <TabsTrigger value="chat" className="flex items-center gap-2">
              <TrafficLightIcon className="w-4 h-4" />
              Ask TRAFFIX
            </TabsTrigger>
            <TabsTrigger value="dashboard" className="flex items-center gap-2">
              <ChartBarIcon className="w-4 h-4" />
              Dashboard
            </TabsTrigger>
            <TabsTrigger value="map" className="flex items-center gap-2">
              <MapIcon className="w-4 h-4" />
              Map View
            </TabsTrigger>
          </TabsList>

          <TabsContent value="chat">
            <ChatInterface region={region} darkMode={darkMode} />
          </TabsContent>

          <TabsContent value="dashboard">
            <Dashboard region={region} darkMode={darkMode} />
          </TabsContent>

          <TabsContent value="map">
            <MapView region={region} darkMode={darkMode} />
          </TabsContent>
        </Tabs>
      </main>

      <footer className={`mt-16 py-8 border-t ${darkMode ? 'border-gray-700 text-gray-400' : 'border-gray-200 text-gray-600'}`}>
        <div className="container mx-auto px-4 text-center">
          <p>© 2024 TRAFFIX - Traffic Insight Agent</p>
          <p className="text-sm mt-2">
            Powered by OpenAI, LangChain, and LangGraph
          </p>
        </div>
      </footer>
    </div>
  )
}

