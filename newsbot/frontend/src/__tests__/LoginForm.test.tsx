import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import { BrowserRouter } from 'react-router-dom'
import LoginForm from '../components/LoginForm'
import { AuthProvider } from '../contexts/AuthContext'

const renderWithRouter = (component: React.ReactElement) => {
  return render(
    <BrowserRouter>
      <AuthProvider>{component}</AuthProvider>
    </BrowserRouter>
  )
}

describe('LoginForm', () => {
  it('should render login form', () => {
    renderWithRouter(<LoginForm />)

    expect(screen.getByLabelText(/密码/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /登录/i })).toBeInTheDocument()
  })

  it('should display error message on incorrect password', async () => {
    // Mock fetch to return 401
    vi.stubGlobal('fetch', vi.fn(() =>
      Promise.resolve({
        ok: false,
        status: 401,
        json: () => Promise.resolve({ detail: '密码错误' }),
      } as Response)
    ))

    renderWithRouter(<LoginForm />)

    const passwordInput = screen.getByLabelText(/密码/i)
    const loginButton = screen.getByRole('button', { name: /登录/i })

    fireEvent.change(passwordInput, { target: { value: 'wrong_password' } })
    fireEvent.click(loginButton)

    await waitFor(() => {
      expect(screen.getByText(/密码错误/i)).toBeInTheDocument()
    })
  })
})
