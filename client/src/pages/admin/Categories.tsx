import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { catalogApi } from '../../features/catalog/api'
import type { Category, Skill } from '../../features/catalog/types'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'

function normalize<T>(d: unknown): T[] {
  if (Array.isArray(d)) return d as T[]
  const o = d as { items?: T[] } | null
  return o?.items ?? []
}

export default function Categories() {
  const auth = useAuth()
  const qc = useQueryClient()
  const canManage = auth.can('manage_categories')
  const [tab, setTab] = useState<'categories' | 'skills'>('categories')

  const cats = useQuery({ queryKey: ['catalog', 'categories'], queryFn: catalogApi.categories, enabled: canManage })
  const skills = useQuery({ queryKey: ['catalog', 'skills'], queryFn: catalogApi.skills, enabled: canManage })

  const delCat = useMutation({
    mutationFn: (id: string) => catalogApi.deleteCategory(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['catalog', 'categories'] }),
  })
  const delSkill = useMutation({
    mutationFn: (id: string) => catalogApi.deleteSkill(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['catalog', 'skills'] }),
  })

  if (!canManage) {
    return (
      <div className="disabled-with-reason">
        <span className="lock">🔒</span>
        <p>Category management requires manage_categories — request from superadmin</p>
      </div>
    )
  }

  const categories = normalize<Category>(cats.data)
  const skillList = normalize<Skill>(skills.data)

  return (
    <div>
      <h1>Catalog</h1>
      <div className="tabs">
        <button onClick={() => setTab('categories')} aria-pressed={tab === 'categories'}>Categories</button>
        <button onClick={() => setTab('skills')} aria-pressed={tab === 'skills'}>Skills</button>
      </div>
      {tab === 'categories' && (
        cats.isLoading ? <LoadingState /> : cats.isError ? <ErrorState /> :
        categories.length === 0 ? <EmptyState /> :
        <table>
          <caption>Categories</caption>
          <thead><tr><th>Name</th><th>Description</th><th>Actions</th></tr></thead>
          <tbody>
            {categories.map((c) => (
              <tr key={c.id}>
                <td>{c.name}</td>
                <td>{c.description ?? ''}</td>
                <td>
                  <button onClick={() => delCat.mutate(c.id)} disabled={delCat.isPending}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {tab === 'skills' && (
        skills.isLoading ? <LoadingState /> : skills.isError ? <ErrorState /> :
        skillList.length === 0 ? <EmptyState /> :
        <table>
          <caption>Skills</caption>
          <thead><tr><th>Name</th><th>Actions</th></tr></thead>
          <tbody>
            {skillList.map((s) => (
              <tr key={s.id}>
                <td>{s.name}</td>
                <td>
                  <button onClick={() => delSkill.mutate(s.id)} disabled={delSkill.isPending}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}