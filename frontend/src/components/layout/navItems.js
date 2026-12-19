// `to` = Vue page, `href` = page still rendered by FastAPI. Change href to `to` when its Vue page exists.
export const navItems = [
  { label: 'Checkliste', icon: 'checklist', to: { name: 'dashboard' } },
  { label: 'AfA', icon: 'calculate', href: '/afa' },
  { label: 'Chat', icon: 'chat', href: '/chat' },
  { label: 'E1', icon: 'account_balance', href: '/e1' },
  { label: 'E1b', icon: 'home_work', href: '/e1b' },
]

export const evalItem = { label: 'Eval', icon: 'science', href: '/labels' }
