import { BrowserRouter, Routes, Route } from 'react-router-dom'
import MainLayout from './layouts/MainLayout'
import Dashboard from './pages/Dashboard'
import Projects from './pages/Projects'
import ProjectDetail from './pages/ProjectDetail'
import DataIngestion from './pages/DataIngestion'
import Predictions from './pages/Predictions'
import ExplainableAI from './pages/ExplainableAI'
import Simulation from './pages/Simulation'
import AIInsights from './pages/AIInsights'
import './index.css'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<MainLayout />}>
          <Route index element={<Dashboard />} />
          <Route path="projects" element={<Projects />} />
          <Route path="projects/:id" element={<ProjectDetail />} />
          <Route path="ingestion" element={<DataIngestion />} />
          <Route path="predictions" element={<Predictions />} />
          <Route path="explainable-ai" element={<ExplainableAI />} />
          <Route path="simulation" element={<Simulation />} />
          <Route path="insights" element={<AIInsights />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
