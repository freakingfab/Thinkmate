# ThinkMate Frontend

The child- and parent-facing web app for ThinkMate — an AI learning companion
that helps children aged 8–12 think, explore, and solve problems rather than
handing over answers.

Built with **React + TypeScript + Vite + Tailwind CSS + React Query** and a
typed API client for the FastAPI backend.

## Prerequisites

- Node.js 20+ (developed on Node 22)
- The ThinkMate backend running locally on `http://127.0.0.1:8000`
  (see `../backend/README.md`)

## Getting started

```bash
npm install
npm run dev
```

The dev server runs at http://localhost:5173. Vite proxies `/api` and `/ai`
requests to the backend at `http://127.0.0.1:8000`, so the SPA and backend share
an origin during development.

## Scripts

| Script              | What it does                                        |
| ------------------- | --------------------------------------------------- |
| `npm run dev`       | Start the Vite dev server with backend proxy        |
| `npm run build`     | Type-check (`tsc -b`) and produce a production build |
| `npm run typecheck` | Type-check only, no emit                            |
| `npm run preview`   | Serve the production build locally                  |

## Configuration

Copy `.env.example` to `.env` to customise:

- `VITE_API_BASE_URL` — absolute backend origin. Leave unset to use the dev
  proxy (relative `/api` requests).
- `VITE_API_PROXY_TARGET` — override the dev-proxy target host.

## Project structure

```
src/
  main.tsx            App entry — mounts App inside QueryClient + Auth + Router
  App.tsx             Route table
  routes.ts           Route path constants and helpers
  config.ts           API base URL and storage keys
  queryClient.ts      Shared React Query client

  api/                Typed API client (one module per backend resource)
    client.ts         fetch wrapper: base URL, Bearer token, error handling
    types.ts          TypeScript mirrors of backend DTOs and enums
    parents.ts        register / login
    children.ts       create / list / select child profiles
    sessions.ts       start / get / attempt / explanation / next
    explore.ts        Explore-mode questions
    dashboard.ts      parent dashboard aggregate

  hooks/              React Query hooks wrapping the API client
    useParents.ts     useRegisterParent, useLogin
    useChildren.ts    useChildren, useCreateChild, useSelectChild
    useSessions.ts    useSession, useStartSession, useSubmitAttempt, …
    useExplore.ts     useExplore
    useDashboard.ts   useDashboard

  auth/               Auth token storage + React context
    storage.ts        localStorage read/write for token & child session
    context.ts        AuthContext + value type
    AuthProvider.tsx  Owns auth state, wires the API client's token getter
    useAuth.ts        Consumer hook

  components/         Shared, child-friendly UI primitives
    Button, Card, ProgressBar, ChatBubble/Callout,
    FeedbackMessage (never-shaming tone), TextInput, Spinner, PageShell

  pages/              Screen components (skeletons; fleshed out in tasks 17/18)
    ChildHome, ProblemPage, SuccessPage, ParentLogin, ParentDashboard, NotFound

  lib/                Small helpers (cn class-joiner)
```

## Design notes

- **Encouraging, non-shaming UX (Req 15).** `FeedbackMessage` is the single
  place attempt evaluations become words, so the tone stays kind everywhere:
  celebrations for correct answers, warm "let's look at it another way"
  encouragement otherwise. There is no "wrong"/"incorrect" language.
- **One primary action per screen.** `Button` defaults to a large, dominant
  primary style; `PageShell` centres content in a focused column.
- **The Learning Engine owns strategy, not the UI.** The frontend only renders
  what the backend decides (hint levels, evaluations, results).
