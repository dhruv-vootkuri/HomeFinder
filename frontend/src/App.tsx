import { Routes, Route } from 'react-router-dom'
import Home from './pages/Home'
import ClientDetail from './pages/ClientDetail'
import Sidebar from './components/Sidebar'

export default function App() {
  return (
    <div className="flex h-screen overflow-hidden bg-slate-950">
      <Sidebar />
      <main className="flex-1 overflow-y-auto scrollbar-thin">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/clients/:clientId" element={<ClientDetail />} />
        </Routes>
      </main>
    </div>
  )
}
