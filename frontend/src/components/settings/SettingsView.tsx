import { useState } from 'react'
import { Settings, Gauge, Users, Activity, History, Download } from 'lucide-react'
import { colors } from '../../lib/colors'
import GeneralSettingsSection from './sections/GeneralSettingsSection'
import ChamberSettingsSection from './sections/ChamberSettingsSection'
import UserManagementSection from './sections/UserManagementSection'
import DiagnosticsSection from './sections/DiagnosticsSection'
import HistorySection from './sections/HistorySection'
import ExportSection from './sections/ExportSection'

type SettingsSection = 
  | 'general'
  | 'chambers'
  | 'users'
  | 'diagnostics'
  | 'history'
  | 'export'

interface SectionConfig {
  id: SettingsSection
  title: string
  icon: typeof Settings
}

const sections: SectionConfig[] = [
  { id: 'general', title: 'General Settings', icon: Settings },
  { id: 'chambers', title: 'Manual Configuration', icon: Gauge },
  { id: 'users', title: 'User Management', icon: Users },
  { id: 'diagnostics', title: 'Diagnostics', icon: Activity },
  { id: 'history', title: 'Test History', icon: History },
  { id: 'export', title: 'Data Export', icon: Download },
]

export default function SettingsView() {
  const [activeSection, setActiveSection] = useState<SettingsSection>('general')

  const renderSection = () => {
    switch (activeSection) {
      case 'general':
        return <GeneralSettingsSection />
      case 'chambers':
        return <ChamberSettingsSection />
      case 'users':
        return <UserManagementSection />
      case 'diagnostics':
        return <DiagnosticsSection />
      case 'history':
        return <HistorySection />
      case 'export':
        return <ExportSection />
      default:
        return <GeneralSettingsSection />
    }
  }

  return (
    <div style={{ display: 'flex', height: 'calc(100vh - 80px)', backgroundColor: colors.background, padding: '20px', gap: '20px' }}>
      {/* Sidebar */}
      <div
        style={{
          width: '250px',
          backgroundColor: colors.white,
          display: 'flex',
          flexDirection: 'column',
          border: `2px solid ${colors.border}`,
          borderRadius: '10px',
          boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
        }}
      >
        {/* Sidebar Title */}
        <div
          style={{
            padding: '20px',
            borderBottom: `2px solid ${colors.border}`,
          }}
        >
          <h2
            style={{
              color: colors.text,
              fontSize: '20px',
              fontWeight: 'bold',
              margin: 0,
              fontFamily: 'Arial, sans-serif',
            }}
          >
            Settings
          </h2>
        </div>

        {/* Navigation Items */}
        <div style={{ flex: 1, padding: '10px 0' }}>
          {sections.map((section) => {
            const Icon = section.icon
            const isActive = activeSection === section.id
            
            return (
              <button
                key={section.id}
                onClick={() => setActiveSection(section.id)}
                style={{
                  width: '100%',
                  padding: '15px 20px',
                  backgroundColor: isActive ? colors.primary : 'transparent',
                  color: isActive ? 'white' : colors.text,
                  border: 'none',
                  borderLeft: isActive ? `4px solid ${colors.primaryDark}` : '4px solid transparent',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '12px',
                  fontFamily: 'Arial, sans-serif',
                  fontSize: '14px',
                  fontWeight: isActive ? 'bold' : 'normal',
                  transition: 'all 0.2s ease',
                  textAlign: 'left',
                }}
                onMouseEnter={(e) => {
                  if (!isActive) {
                    e.currentTarget.style.backgroundColor = colors.grey
                  }
                }}
                onMouseLeave={(e) => {
                  if (!isActive) {
                    e.currentTarget.style.backgroundColor = 'transparent'
                  }
                }}
              >
                <Icon size={20} strokeWidth={2.5} />
                <span>{section.title}</span>
              </button>
            )
          })}
        </div>
      </div>

      {/* Content Area */}
      <div
        className="settings-content-area"
        style={{
          flex: 1,
          overflow: 'auto',
          backgroundColor: colors.background,
        }}
      >
        {renderSection()}
      </div>
    </div>
  )
}
