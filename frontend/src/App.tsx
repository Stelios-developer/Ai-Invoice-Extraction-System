import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import AIAssistant from './pages/AIAssistant'
import Dashboard from './pages/Dashboard'
import InvoiceDetails from './pages/InvoiceDetails'
import Invoices from './pages/Invoices'
import UploadInvoice from './pages/UploadInvoice'
import Vendors from './pages/Vendors'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index    element={<Dashboard />} />
          <Route path="invoices"    element={<Invoices />} />
          <Route path="invoices/:id" element={<InvoiceDetails />} />
          <Route path="upload"      element={<UploadInvoice />} />
          <Route path="vendors"     element={<Vendors />} />
          <Route path="ai"          element={<AIAssistant />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
