import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { AuthenticatedTemplate, UnauthenticatedTemplate, useMsal } from '@azure/msal-react'
import { LogIn, AlertCircle } from 'lucide-react'
import { useEffect, useState } from 'react'
import MainLayout from './components/MainLayout'
// import RuleEvaluator from './pages/RuleEvaluator'
import RuleBuilder from './pages/RuleBuilder'
import DatasetView from './pages/DatasetView'
import DatasetDetailView from './pages/DatasetDetailView'
import Analytics from './pages/Analytics'
import SettingsPage from './pages/SettingsPage'
import ApiDocsPage from './pages/ApiDocsPage'
import { AdminUsersPage } from './pages/AdminUsersPage'
import { useTheme } from './hooks/useTheme'
import { useAuth } from './hooks/useAuth'
import { useHydrateStore } from './hooks/useHydrateStore'
import { loginRequest } from './authConfig'
import './App.css'

function LoginPage() {
  const { colors } = useTheme()
  const { instance } = useMsal()
  
  const handleSignIn = () => {
    instance.loginRedirect(loginRequest)
  }
  
  return (
    <div 
      className="h-screen w-screen flex items-center justify-center"
      style={{ backgroundColor: colors.bgPrimary }}
    >
      <div className="text-center">
        <h1 style={{ color: colors.textPrimary }} className="text-3xl font-bold mb-4">
          AP Intelligent Rule Engine
        </h1>
        <p style={{ color: colors.textSecondary }} className="mb-8">
          Please sign in with your Entra ID account to continue
        </p>
        <button
          onClick={handleSignIn}
          className="px-6 py-3 rounded font-medium transition-colors flex items-center gap-2 mx-auto"
          style={{
            backgroundColor: colors.brandRed,
            color: 'white',
          }}
          onMouseOver={(e) => {
            e.currentTarget.style.opacity = '0.9'
          }}
          onMouseOut={(e) => {
            e.currentTarget.style.opacity = '1'
          }}
        >
          <LogIn size={20} />
          Sign In with Entra ID
        </button>
        <button
          onClick={()=>{
            window.location.href = '/docs'
          }}
          className="px-6 py-3 rounded font-medium transition-colors flex items-center gap-2 mx-auto mt-4"
          style={{
            color: colors.brandRed,
            border: `2px solid ${colors.brandRed}`,
          }}
          onMouseOver={(e) => {
            e.currentTarget.style.opacity = '0.8'
          }}
          onMouseOut={(e) => {
            e.currentTarget.style.opacity = '1'
          }}
        >
          API Docs
        </button>
      </div>
    </div>
  )
}

function AuthenticatedContent() {
  const { isLoading, error, hasValidTokens, exchangeToken } = useAuth()
  const { colors } = useTheme()
  const [tokenExchanged, setTokenExchanged] = useState(false)

  // Hydrate store from localStorage on mount
  useHydrateStore()

  // Exchange Entra ID token for JWT on first load
  useEffect(() => {
    if (!tokenExchanged && !hasValidTokens) {
      exchangeToken().then(() => {
        setTokenExchanged(true)
      }).catch((err) => {
        console.error('Failed to exchange token:', err)
      })
    }
  }, [exchangeToken, tokenExchanged, hasValidTokens])

  // Show loading state while exchanging token
  if (isLoading && !tokenExchanged) {
    return (
      <div 
        className="h-screen w-screen flex items-center justify-center"
        style={{ backgroundColor: colors.bgPrimary }}
      >
        <div className="text-center">
          <h2 style={{ color: colors.textPrimary }} className="text-xl font-bold mb-4">
            Authenticating...
          </h2>
          <div className="animate-spin rounded-full h-12 w-12 border-b-2" style={{ borderColor: colors.brandRed }}></div>
        </div>
      </div>
    )
  }

  // Show error if token exchange failed
  if (error) {
    return (
      <div 
        className="h-screen w-screen flex items-center justify-center"
        style={{ backgroundColor: colors.bgPrimary }}
      >
        <div className="text-center">
          <AlertCircle size={48} style={{ color: colors.brandRed }} className="mx-auto mb-4" />
          <h2 style={{ color: colors.textPrimary }} className="text-xl font-bold mb-2">
            Authentication Error
          </h2>
          <p style={{ color: colors.textSecondary }} className="mb-4">
            {error}
          </p>
          <button
            onClick={() => window.location.reload()}
            className="px-6 py-2 rounded font-medium transition-colors"
            style={{ backgroundColor: colors.brandRed, color: 'white' }}
          >
            Retry
          </button>
        </div>
      </div>
    )
  }

  // Render main app
  return (
    <MainLayout>
      <Routes>
        <Route path="/" element={<RuleBuilder />} />
        {/* <Route path="/builder" element={<RuleBuilder />} /> */}
        <Route path="/datasets" element={<DatasetView />} />
        <Route path="/datasets/:datasetId" element={<DatasetDetailView />} />
        <Route path="/analytics" element={<Analytics />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/docs" element={<ApiDocsPage />} />
        <Route path="/users" element={<AdminUsersPage />} />
      </Routes>
    </MainLayout>
  )
}

function App() {
  return (
    <BrowserRouter>
      <AuthenticatedTemplate>
        <AuthenticatedContent />
      </AuthenticatedTemplate>

      <UnauthenticatedTemplate>
        <LoginPage />
      </UnauthenticatedTemplate>
    </BrowserRouter>
  )
}

export default App
