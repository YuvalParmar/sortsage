import { useState, useEffect } from 'react'
import { apiClient } from '../api/client'
import { useToast } from '../ToastProvider'
import { Icons } from '../Icons'

// Enterprise Dashboard page for municipalities
// Routes: /enterprise

function EnterpriseDashboard() {
  const { toast } = useToast()
  const [orgId, setOrgId] = useState(null)
  const [org, setOrg] = useState(null)
  const [members, setMembers] = useState([])
  const [esgReport, setEsgReport] = useState(null)
  const [contamination, setContamination] = useState(null)
  const [apiKeys, setApiKeys] = useState([])
  const [loading, setLoading] = useState({
    org: false,
    members: false,
    esg: false,
    contamination: false,
    keys: false,
  })
  const [activeTab, setActiveTab] = useState('dashboard')
  const [showInviteModal, setShowInviteModal] = useState(false)
  const [inviteEmail, setInviteEmail] = useState('')
  const [inviteRole, setInviteRole] = useState('member')
  const [showApiKeyModal, setShowApiKeyModal] = useState(false)
  const [newKey, setNewKey] = useState({ name: '', permissions: [] })

  // Load organizations on mount
  useEffect(() => {
    apiClient.get('/enterprise/orgs').then(res => {
      if (res.organizations && res.organizations.length > 0) {
        setOrgId(res.organizations[0].id)
        setOrg(res.organizations[0])
      }
    }).catch(console.error)
  }, [])

  // Load org details when orgId changes
  useEffect(() => {
    if (!orgId) return

    const loadOrg = async () => {
      try {
        const res = await apiClient.get(`/enterprise/orgs/${orgId}`)
        setOrg(res)
      } catch (e) {
        console.error(e)
      }
    }
    loadOrg()
  }, [orgId])

  // Load members
  useEffect(() => {
    if (!orgId) return

    const loadMembers = async () => {
      setLoading(l => ({ ...l, members: true }))
      try {
        const res = await apiClient.get(`/enterprise/orgs/${orgId}/members`)
        setMembers(res.members || [])
      } catch (e) {
        console.error(e)
      } finally {
        setLoading(l => ({ ...l, members: false }))
      }
    }
    loadMembers()
  }, [orgId])

  // Load ESG report
  useEffect(() => {
    if (!orgId) return

    const loadESG = async () => {
      setLoading(l => ({ ...l, esg: true }))
      try {
        const res = await apiClient.get(`/enterprise/orgs/${orgId}/esg`)
        setEsgReport(res)
      } catch (e) {
        console.error(e)
      } finally {
        setLoading(l => ({ ...l, esg: false }))
      }
    }
    loadESG()
  }, [orgId])

  // Load contamination analytics
  useEffect(() => {
    if (!orgId) return

    const loadContamination = async () => {
      setLoading(l => ({ ...l, contamination: true }))
      try {
        const res = await apiClient.get(`/enterprise/orgs/${orgId}/contamination`)
        setContamination(res)
      } catch (e) {
        console.error(e)
      } finally {
        setLoading(l => ({ ...l, contamination: false }))
      }
    }
    loadContamination()
  }, [orgId])

  // Load API keys
  useEffect(() => {
    if (!orgId) return

    const loadKeys = async () => {
      setLoading(l => ({ ...l, keys: true }))
      try {
        const res = await apiClient.get(`/enterprise/orgs/${orgId}/api-keys`)
        setApiKeys(res.keys || [])
      } catch (e) {
        console.error(e)
      } finally {
        setLoading(l => ({ ...l, keys: false }))
      }
    }
    loadKeys()
  }, [orgId])

  // Invite member handler
  const handleInvite = async () => {
    if (!inviteEmail) return

    try {
      await apiClient.post(`/enterprise/orgs/${orgId}/members`, {
        email: inviteEmail,
        role: inviteRole,
      })
      toast({ type: 'success', title: 'Invitation sent', description: `Invitation sent to ${inviteEmail}` })
      setShowInviteModal(false)
      setInviteEmail('')
      setInviteRole('member')
      // Refresh members
      const res = await apiClient.get(`/enterprise/orgs/${orgId}/members`)
      setMembers(res.members || [])
    } catch (e) {
      toast({ type: 'error', title: 'Failed to invite', description: e.message })
    }
  }

  // Generate API key handler
  const handleGenerateKey = async () => {
    if (!newKey.name) return

    try {
      const res = await apiClient.post(`/enterprise/orgs/${orgId}/api-keys`, newKey)
      setApiKeys(prev => [...prev, { id: res.id, name: res.name, permissions: res.permissions, created_at: res.created_at, expires_at: res.expires_at }])
      toast({ type: 'success', title: 'API Key Generated', description: 'Key created. Copy it now - it won\'t be shown again.' })
      setShowApiKeyModal(false)
      setNewKey({ name: '', permissions: [] })
    } catch (e) {
      toast({ type: 'error', title: 'Failed to generate key', description: e.message })
    }
  }

  // Format date helper
  const formatDate = (dateStr) => {
    if (!dateStr) return 'N/A'
    return new Date(dateStr).toLocaleDateString()
  }

  // Format number with commas
  const formatNumber = (num, decimals = 2) => {
    if (typeof num !== 'number') return '0'
    return num.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
  }

  if (!orgId) {
    return (
      <div className="min-h-screen bg-background p-6">
        <div className="max-w-4xl mx-auto">
          <h1 className="font-display text-3xl font-bold text-text-primary mb-4">Enterprise Dashboard</h1>
          <p className="text-text-secondary">No organization found. Please join or create an organization first.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="bg-surface border-b border-border sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="font-display text-2xl font-bold text-text-primary">{org?.name || 'Organization'}</h1>
              <p className="text-sm text-text-secondary">Enterprise Dashboard</p>
            </div>
            <button
              onClick={() => setShowInviteModal(true)}
              className="px-4 py-2 bg-forest text-white rounded-md hover:bg-forest-light focus:outline-none focus:ring-2 focus:ring-forest focus:ring-offset-2"
            >
              Invite Team Member
            </button>
          </div>
        </div>
      </header>

      {/* Tabs */}
      <nav className="bg-surface border-b border-border">
        <div className="max-w-6xl mx-auto px-4">
          <div className="flex space-x-4">
            {['dashboard', 'esg', 'contamination', 'api-keys', 'members'].map(tab => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === tab
                    ? 'border-forest text-forest'
                    : 'border-transparent text-text-secondary hover:text-text-primary hover:border-border'
                }`}
              >
                {tab === 'dashboard' && 'Dashboard'}
                {tab === 'esg' && 'ESG Report'}
                {tab === 'contamination' && 'Contamination'}
                {tab === 'api-keys' && 'API Keys'}
                {tab === 'members' && 'Team'}
              </button>
            ))}
          </div>
        </div>
      </nav>

      <main className="max-w-6xl mx-auto px-4 py-6">
        {/* Dashboard Tab */}
        {activeTab === 'dashboard' && (
          <div className="space-y-6">
            {/* KPI Cards */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
              <KPICard
                icon={Icons.leaf}
                title="Tons Diverted"
                value={esgReport?.metrics?.tons_diverted || 0}
                unit="tons"
                color="forest"
              />
              <KPICard
                icon={Icons.chart}
                title="CO2 Saved"
                value={esgReport?.metrics?.co2_saved_kg || 0}
                unit="kg"
                color="steel"
              />
              <KPICard
                icon={Icons.people}
                title="Team Members"
                value={members.length}
                unit="users"
                color="pet"
              />
              <KPICard
                icon={Icons.sparkles}
                title="Recycling Rate"
                value={esgReport?.metrics?.recycling_rate || 0}
                unit="%"
                color="soil"
              />
            </div>

            {/* ESG Summary */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="bg-surface rounded-lg border border-border p-5">
                <h2 className="font-display text-lg font-medium text-text-primary mb-4">ESG Metrics</h2>
                <div className="space-y-3">
                  <MetricItem label="Waste Reduction" value={`${formatNumber(esgReport?.metrics?.waste_reduction_tons || 0)} tons`} />
                  <MetricItem label="Energy Saved" value={`${formatNumber(esgReport?.metrics?.energy_saved_kwh || 0)} kWh`} />
                  <MetricItem label="Water Saved" value={`${formatNumber(esgReport?.metrics?.water_saved_liters || 0)} L`} />
                  <MetricItem label="Sorting Events" value={esgReport?.metrics?.sorting_events || 0} />
                </div>
              </div>

              <div className="bg-surface rounded-lg border border-border p-5">
                <h2 className="font-display text-lg font-medium text-text-primary mb-4">Contamination Overview</h2>
                {contamination ? (
                  <div className="space-y-3">
                    <MetricItem label="Total Tons Diverted" value={`${formatNumber(contamination.total_tons_diverted)} tons`} />
                    <MetricItem label="Contamination Rate" value={`${formatNumber(contamination.contamination_rate)}%`} />
                    <MetricItem label="CO2 Saved" value={`${formatNumber(contamination.co2_saved_kg)} kg`} />
                  </div>
                ) : (
                  <p className="text-text-secondary">Loading...</p>
                )}
              </div>
            </div>

            {/* Material Breakdown */}
            {contamination && (
              <div className="bg-surface rounded-lg border border-border p-5">
                <h2 className="font-display text-lg font-medium text-text-primary mb-4">Contamination by Material</h2>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  {Object.entries(contamination.by_material || {}).map(([material, data]) => (
                    <div key={material} className="p-4 rounded-lg border border-border">
                      <p className="text-sm text-text-secondary mb-2 capitalize">{material}</p>
                      <p className="font-medium text-text-primary mb-1">{formatNumber(data.diverted_tons)} tons diverted</p>
                      <p className="text-sm text-error">{formatNumber(data.contamination_rate)}% contamination</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ESG Tab */}
        {activeTab === 'esg' && (
          <div className="space-y-6">
            <div className="bg-surface rounded-lg border border-border p-5">
              <div className="flex justify-between items-center mb-4">
                <h2 className="font-display text-lg font-medium text-text-primary">ESG Compliance Report</h2>
                <button
                  onClick={() => {/* Download PDF logic */}}
                  className="px-4 py-2 border border-border rounded-md hover:bg-surface"
                >
                  Download PDF
                </button>
              </div>

              {esgReport ? (
                <div className="space-y-6">
                  <div>
                    <p className="text-sm text-text-secondary mb-2">Reporting Period</p>
                    <p className="font-medium text-text-primary">{esgReport.reporting_period}</p>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <MetricCard
                      title="Tons Diverted"
                      value={formatNumber(esgReport.metrics.tons_diverted)}
                      unit="tons"
                    />
                    <MetricCard
                      title="CO2 Saved"
                      value={formatNumber(esgReport.metrics.co2_saved_kg)}
                      unit="kg"
                    />
                    <MetricCard
                      title="Contamination Rate"
                      value={formatNumber(esgReport.metrics.contamination_rate)}
                      unit="%"
                    />
                  </div>

                  <div>
                    <h3 className="font-display text-md font-medium text-text-primary mb-3">Detailed Metrics</h3>
                    <table className="w-full text-sm">
                      <tbody className="space-y-2">
                        <MetricRow label="Waste Reduction" value={`${formatNumber(esgReport.metrics.waste_reduction_tons)} tons`} />
                        <MetricRow label="Energy Saved" value={`${formatNumber(esgReport.metrics.energy_saved_kwh)} kWh`} />
                        <MetricRow label="Water Saved" value={`${formatNumber(esgReport.metrics.water_saved_liters)} L`} />
                        <MetricRow label="Active Users" value={esgReport.metrics.active_users} />
                        <MetricRow label="Sorting Events" value={esgReport.metrics.sorting_events} />
                      </tbody>
                    </table>
                  </div>
                </div>
              ) : (
                <p className="text-text-secondary">Loading ESG report...</p>
              )}
            </div>
          </div>
        )}

        {/* Contamination Tab */}
        {activeTab === 'contamination' && (
          <div className="space-y-6">
            <div className="bg-surface rounded-lg border border-border p-5">
              <h2 className="font-display text-lg font-medium text-text-primary mb-4">Contamination Analytics</h2>

              {contamination ? (
                <div className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <MetricCard
                      title="Total Tons Diverted"
                      value={formatNumber(contamination.total_tons_diverted)}
                      unit="tons"
                    />
                    <MetricCard
                      title="Overall Contamination Rate"
                      value={formatNumber(contamination.contamination_rate)}
                      unit="%"
                    />
                    <MetricCard
                      title="CO2 Saved"
                      value={formatNumber(contamination.co2_saved_kg)}
                      unit="kg"
                    />
                  </div>

                  <div>
                    <h3 className="font-display text-md font-medium text-text-primary mb-3">By Material Type</h3>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                      {Object.entries(contamination.by_material || {}).map(([material, data]) => (
                        <div key={material} className="p-4 border rounded-lg">
                          <p className="text-sm text-text-secondary mb-1 capitalize">{material}</p>
                          <div className="space-y-1 text-sm">
                            <div className="flex justify-between">
                              <span>Diverted</span>
                              <span className="font-medium">{formatNumber(data.diverted_tons)} tons</span>
                            </div>
                            <div className="flex justify-between text-error">
                              <span>Contamination</span>
                              <span className="font-medium">{formatNumber(data.contamination_rate)}%</span>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <p className="text-text-secondary">Loading contamination data...</p>
              )}
            </div>
          </div>
        )}

        {/* API Keys Tab */}
        {activeTab === 'api-keys' && (
          <div className="space-y-6">
            <div className="flex justify-between items-center">
              <h2 className="font-display text-lg font-medium text-text-primary">API Keys</h2>
              <button
                onClick={() => setShowApiKeyModal(true)}
                className="px-4 py-2 bg-forest text-white rounded-md hover:bg-forest-light focus:outline-none focus:ring-2 focus:ring-forest focus:ring-offset-2"
              >
                Generate API Key
              </button>
            </div>

            <div className="bg-surface rounded-lg border border-border">
              {loading.keys ? (
                <div className="p-5">Loading...</div>
              ) : apiKeys.length > 0 ? (
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-border">
                      <th className="px-4 py-3 text-left text-xs font-medium text-text-secondary uppercase">Name</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-text-secondary uppercase">Permissions</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-text-secondary uppercase">Created</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-text-secondary uppercase">Expires</th>
                    </tr>
                  </thead>
                  <tbody>
                    {apiKeys.map(key => (
                      <tr key={key.id} className="border-b border-border last:border-b-0">
                        <td className="px-4 py-3">{key.name}</td>
                        <td className="px-4 py-3">
                          <span className="text-xs bg-forest-pale text-forest px-2 py-1 rounded">
                            {key.permissions?.join(', ') || 'read:analytics'}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-sm text-text-secondary">{formatDate(key.created_at)}</td>
                        <td className="px-4 py-3 text-sm text-text-secondary">{formatDate(key.expires_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <div className="p-5 text-center text-text-secondary">
                  No API keys generated yet. Click "Generate API Key" to create one.
                </div>
              )}
            </div>
          </div>
        )}

        {/* Members Tab */}
        {activeTab === 'members' && (
          <div className="space-y-6">
            <div className="flex justify-between items-center">
              <h2 className="font-display text-lg font-medium text-text-primary">Team Members</h2>
              <button
                onClick={() => setShowInviteModal(true)}
                className="px-4 py-2 bg-forest text-white rounded-md hover:bg-forest-light focus:outline-none focus:ring-2 focus:ring-forest focus:ring-offset-2"
              >
                Invite Member
              </button>
            </div>

            <div className="bg-surface rounded-lg border border-border">
              {loading.members ? (
                <div className="p-5">Loading...</div>
              ) : members.length > 0 ? (
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-border">
                      <th className="px-4 py-3 text-left text-xs font-medium text-text-secondary uppercase">Name / Email</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-text-secondary uppercase">Role</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-text-secondary uppercase">Status</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-text-secondary uppercase">Joined</th>
                    </tr>
                  </thead>
                  <tbody>
                    {members.map(member => (
                      <tr key={member.id} className="border-b border-border last:border-b-0">
                        <td className="px-4 py-3">
                          {member.user_id ? member.user_id.split('@')[0] : member.email || 'Pending'}
                        </td>
                        <td className="px-4 py-3">
                          <span className={`px-2 py-1 text-xs font-medium rounded ${
                            member.role === 'admin'
                              ? 'bg-forest/10 text-forest'
                              : 'bg-surface-light text-text-secondary'
                          }`}>
                            {member.role}
                          </span>
                        </td>
                        <td className="px-4 py-3">
                          <span className={`px-2 py-1 text-xs font-medium rounded ${
                            member.status === 'accepted'
                              ? 'bg-success/10 text-success'
                              : 'bg-warning/10 text-warning'
                          }`}>
                            {member.status}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-sm text-text-secondary">
                          {member.accepted_at ? formatDate(member.accepted_at) : formatDate(member.invited_at)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <div className="p-5 text-center text-text-secondary">
                  No team members found. Click "Invite Member" to add team members.
                </div>
              )}
            </div>
          </div>
        )}
      </main>

      {/* Invite Modal */}
      {showInviteModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-surface rounded-lg border border-border p-6 w-full max-w-md">
            <h3 className="font-display text-lg font-medium text-text-primary mb-4">Invite Team Member</h3>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-text-secondary mb-1">Email</label>
                <input
                  type="email"
                  value={inviteEmail}
                  onChange={e => setInviteEmail(e.target.value)}
                  className="w-full px-3 py-2 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-forest"
                  placeholder="team@example.com"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-text-secondary mb-1">Role</label>
                <select
                  value={inviteRole}
                  onChange={e => setInviteRole(e.target.value)}
                  className="w-full px-3 py-2 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-forest"
                >
                  <option value="member">Member</option>
                  <option value="viewer">Viewer</option>
                  <option value="admin">Admin</option>
                </select>
              </div>
            </div>
            <div className="flex justify-end gap-3 mt-6">
              <button
                onClick={() => setShowInviteModal(false)}
                className="px-4 py-2 text-sm text-text-secondary hover:text-text-primary"
              >
                Cancel
              </button>
              <button
                onClick={handleInvite}
                className="px-4 py-2 bg-forest text-white rounded-md hover:bg-forest-light focus:outline-none focus:ring-2 focus:ring-forest focus:ring-offset-2"
              >
                Send Invite
              </button>
            </div>
          </div>
        </div>
      )}

      {/* API Key Modal */}
      {showApiKeyModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-surface rounded-lg border border-border p-6 w-full max-w-md">
            <h3 className="font-display text-lg font-medium text-text-primary mb-4">Generate API Key</h3>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-text-secondary mb-1">Key Name</label>
                <input
                  type="text"
                  value={newKey.name}
                  onChange={e => setNewKey({ ...newKey, name: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-forest"
                  placeholder="e.g., Production API Key"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-text-secondary mb-1">Permissions</label>
                <div className="space-y-2">
                  {['read:esg', 'read:analytics', 'read:contamination', 'read:org'].map(perm => (
                    <label key={perm} className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={newKey.permissions.includes(perm)}
                        onChange={e => {
                          const newPerms = e.target.checked
                            ? [...newKey.permissions, perm]
                            : newKey.permissions.filter(p => p !== perm)
                          setNewKey({ ...newKey, permissions: newPerms })
                        }}
                        className="rounded border-border"
                      />
                      <span className="text-sm text-text-secondary">{perm.replace(':', ' ')}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
            <div className="flex justify-end gap-3 mt-6">
              <button
                onClick={() => setShowApiKeyModal(false)}
                className="px-4 py-2 text-sm text-text-secondary hover:text-text-primary"
              >
                Cancel
              </button>
              <button
                onClick={handleGenerateKey}
                className="px-4 py-2 bg-forest text-white rounded-md hover:bg-forest-light focus:outline-none focus:ring-2 focus:ring-forest focus:ring-offset-2"
              >
                Generate
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

// Helper components

function KPICard({ icon: Icon, title, value, unit, color }) {
  return (
    <div className="bg-surface rounded-lg border border-border p-4">
      <div className="flex items-center gap-3">
        <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${color}-pale`}>
          <Icon className={color} />
        </div>
        <div>
          <p className="text-xs text-text-secondary">{title}</p>
          <p className="font-display text-lg font-semibold text-text-primary">
            {typeof value === 'number' ? value.toLocaleString() : value} {unit}
          </p>
        </div>
      </div>
    </div>
  )
}

function MetricCard({ title, value, unit }) {
  return (
    <div className="bg-surface-light rounded-lg border border-border p-4">
      <p className="text-xs text-text-secondary mb-1">{title}</p>
      <p className="font-display text-xl font-semibold text-text-primary">
        {typeof value === 'number' ? value.toLocaleString() : value} {unit}
      </p>
    </div>
  )
}

function MetricItem({ label, value }) {
  return (
    <div className="flex justify-between py-2 border-b border-border last:border-b-0">
      <span className="text-text-secondary">{label}</span>
      <span className="font-medium text-text-primary">{value}</span>
    </div>
  )
}

function MetricRow({ label, value }) {
  return (
    <tr className="py-2 border-b border-border last:border-b-0">
      <td className="text-left text-sm text-text-secondary">{label}</td>
      <td className="text-right font-medium text-text-primary text-sm">{value}</td>
    </tr>
  )
}

export default EnterpriseDashboard