declare module 'claude-code' {
  interface PluginState {
    'max-buttons': {
      at: number
      dir: string
      letter: string
      page: number
      tick: number
      view: string
      query: string
      sort: string
      fam: string
      opened: string
      handoff: string
      ctxTok: number
      ctxWin: number
      limits: string
      limitPct: number
      usd: number
      lastDone: number
      busy: boolean
      now: number
      cutSaved: number
      capMode: string
      cuts: number
      lastCut: string
      cutPage: number
      mode: string
      once: boolean
      ask: string
      prDel: string
      prTick: number
      prGroup: string
      prTag: string
      prQuery: string
      prPage: number
      prTab: string
    }
  }
}
