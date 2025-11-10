'use client'

import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { SendIcon, DownloadIcon, LoaderIcon } from 'lucide-react'

interface ChatInterfaceProps {
  region: string
  darkMode: boolean
}

export default function ChatInterface({ region, darkMode }: ChatInterfaceProps) {
  const [query, setQuery] = useState('')
  const [mode, setMode] = useState('quick')
  const [loading, setLoading] = useState(false)
  const [report, setReport] = useState<any>(null)

  const handleSubmit = async () => {
    if (!query.trim()) return

    setLoading(true)
    try {
      // TODO: Replace with actual API call
      const response = await fetch('/api/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query,
          mode,
          region,
        }),
      })

      const data = await response.json()
      setReport(data.final_report || data.generated_report)
    } catch (error) {
      console.error('Error:', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <Card className={darkMode ? 'bg-gray-800 border-gray-700' : ''}>
        <CardHeader>
          <CardTitle className={darkMode ? 'text-white' : ''}>
            Ask TRAFFIX
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <label className={`text-sm font-medium ${darkMode ? 'text-gray-200' : ''}`}>
              Your Question
            </label>
            <Textarea
              placeholder="Why was traffic worse on I-395 yesterday evening?"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              rows={4}
              className={darkMode ? 'bg-gray-700 text-white border-gray-600' : ''}
            />
          </div>

          <div className="flex gap-4">
            <div className="flex-1">
              <label className={`text-sm font-medium ${darkMode ? 'text-gray-200' : ''}`}>
                Report Mode
              </label>
              <Select value={mode} onValueChange={setMode}>
                <SelectTrigger className={darkMode ? 'bg-gray-700 text-white border-gray-600' : ''}>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="quick">Quick (Daily Digest)</SelectItem>
                  <SelectItem value="deep">Deep (Comprehensive)</SelectItem>
                  <SelectItem value="pdf_reader">PDF Reader</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="flex-1">
              <label className={`text-sm font-medium ${darkMode ? 'text-gray-200' : ''}`}>
                Region
              </label>
              <div className={`px-3 py-2 rounded-md border ${darkMode ? 'bg-gray-700 text-white border-gray-600' : 'bg-gray-100'}`}>
                {region}
              </div>
            </div>
          </div>

          <Button
            onClick={handleSubmit}
            disabled={loading || !query.trim()}
            className="w-full"
            size="lg"
          >
            {loading ? (
              <>
                <LoaderIcon className="w-4 h-4 mr-2 animate-spin" />
                Analyzing...
              </>
            ) : (
              <>
                <SendIcon className="w-4 h-4 mr-2" />
                Generate Report
              </>
            )}
          </Button>
        </CardContent>
      </Card>

      {report && (
        <Card className={darkMode ? 'bg-gray-800 border-gray-700' : ''}>
          <CardHeader>
            <div className="flex justify-between items-center">
              <CardTitle className={darkMode ? 'text-white' : ''}>
                {report.title || 'Traffic Analysis Report'}
              </CardTitle>
              <Button variant="outline" size="sm">
                <DownloadIcon className="w-4 h-4 mr-2" />
                Download
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {report.summary && (
              <div className={`mb-4 p-4 rounded-lg ${darkMode ? 'bg-blue-900/20 text-blue-200' : 'bg-blue-50 text-blue-900'}`}>
                {report.summary}
              </div>
            )}

            <div className={`prose max-w-none ${darkMode ? 'prose-invert' : ''}`}>
              <div dangerouslySetInnerHTML={{ __html: report.content || '' }} />
            </div>

            {report.key_insights && report.key_insights.length > 0 && (
              <div className="mt-6">
                <h3 className={`text-lg font-semibold mb-3 ${darkMode ? 'text-white' : ''}`}>
                  🔑 Key Insights
                </h3>
                <ul className="space-y-2">
                  {report.key_insights.map((insight: string, i: number) => (
                    <li key={i} className={darkMode ? 'text-gray-300' : 'text-gray-700'}>
                      {insight}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {report.recommendations && report.recommendations.length > 0 && (
              <div className="mt-6">
                <h3 className={`text-lg font-semibold mb-3 ${darkMode ? 'text-white' : ''}`}>
                  💡 Recommendations
                </h3>
                <ul className="space-y-2">
                  {report.recommendations.map((rec: string, i: number) => (
                    <li key={i} className={darkMode ? 'text-gray-300' : 'text-gray-700'}>
                      {rec}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  )
}

