# Frontend Dashboard

React 18 + Vite + TypeScript + Tailwind CSS

## Component Architecture
- App.tsx — Layout shell with routing
- DuelView.tsx — Main duel page: side-by-side browser panels (60% width)
- BrowserPanel.tsx — Single agent's browser view (screenshot + action overlay)
- Leaderboard.tsx — ELO leaderboard table with sorting
- TaskPicker.tsx — Task selection cards/dropdown
- AgentPicker.tsx — Agent/model selection for each side
- ActionLog.tsx — Scrolling action feed with timestamps
- ControlBar.tsx — Start/Stop/New Duel buttons
- StatsBar.tsx — Live stats: steps, time elapsed, agent status

## Styling
- Tailwind utility classes ONLY
- Dark theme: bg-duel-bg (#0a0a1a), cards bg-duel-card (#141428)
- Agent 1 color: duel-agent1 (#3b82f6 blue)
- Agent 2 color: duel-agent2 (#f59e0b amber)
- Accent: duel-accent (#6366f1 indigo)
- Use lucide-react for icons, font-mono for logs

## WebSocket
- Connect to ws://localhost:8000/ws/duel/{duelId}
- Auto-reconnect with exponential backoff
- Parse JSON messages, route by "type" field

## State Management
- React hooks only (useState, useEffect, useCallback, useRef)
- No external state libraries
- Custom hooks in hooks/ folder
