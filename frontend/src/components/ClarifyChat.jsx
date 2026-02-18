import { useState } from 'react'
import { Send, RotateCcw, Bot, User, Loader2 } from 'lucide-react'
import useStore from '../store/useShoppingStore'

function TypingDots() {
  return (
    <div className="flex gap-1.5 items-center px-4 py-3">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="w-1.5 h-1.5 rounded-full bg-accent animate-pulse-dot"
          style={{ animationDelay: `${i * 160}ms` }}
        />
      ))}
    </div>
  )
}

function Message({ role, content }) {
  const isBot = role === 'assistant'
  return (
    <div className={`flex gap-3 ${isBot ? '' : 'flex-row-reverse'} animate-slide-up`}>
      <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
        isBot ? 'bg-accent/20 text-accent' : 'bg-accent-blue/20 text-accent-blue'
      }`}>
        {isBot ? <Bot className="w-4 h-4" /> : <User className="w-4 h-4" />}
      </div>
      <div className={`max-w-xs rounded-2xl px-4 py-2.5 text-sm font-body leading-relaxed ${
        isBot
          ? 'bg-surface-elevated text-text-primary rounded-tl-sm'
          : 'bg-accent/15 text-text-primary border border-accent/20 rounded-tr-sm'
      }`} dir="auto">
        {content}
      </div>
    </div>
  )
}

function OptionButtons({ options, isMulti = false, onSelect }) {
  const [selected, setSelected] = useState([])
  const [submitted, setSubmitted] = useState(false)

  const toggle = (opt) => {
    if (!isMulti) {
      setSelected([opt])
      return
    }
    setSelected((prev) =>
      prev.includes(opt) ? prev.filter((o) => o !== opt) : [...prev, opt]
    )
  }

  const handleSubmit = () => {
    if (!selected.length) return
    setSubmitted(true)
    onSelect(selected.join(', '))
  }

  if (submitted) return null

  return (
    <div className="flex flex-col gap-2 pl-11 animate-fade-in">
      <div className="flex flex-wrap gap-2">
        {options.map((opt) => (
          <button
            key={opt}
            onClick={() => {
              toggle(opt)
              if (!isMulti) {
                setSubmitted(true)
                onSelect(opt)
              }
            }}
            className={`px-3 py-1.5 rounded-xl text-sm font-body border transition-all duration-200
              ${selected.includes(opt)
                ? 'bg-accent/20 border-accent/60 text-accent'
                : 'bg-surface border-text-muted/25 text-text-secondary hover:border-accent/40 hover:text-text-primary'
              }`}
            dir="auto"
          >
            {opt}
          </button>
        ))}
      </div>
      {isMulti && selected.length > 0 && (
        <button
          onClick={handleSubmit}
          className="self-start flex items-center gap-2 px-4 py-2 rounded-xl bg-accent text-surface text-sm font-display font-semibold"
        >
          <Send className="w-3.5 h-3.5" /> Confirm ({selected.length} selected)
        </button>
      )}
    </div>
  )
}

export default function ClarifyChat() {
  const { clarifyState, isClarifying, answerQuestion, resetClarify, sessionId } = useStore()
  const [freeText, setFreeText] = useState('')

  if (!clarifyState && !isClarifying) return null

  const convo = clarifyState?.conversation || []
  const question = clarifyState?.question
  const readyToSearch = clarifyState?.ready_to_search

  const handleFreeText = (e) => {
    e.preventDefault()
    if (!freeText.trim() || !question) return
    answerQuestion(question.field, freeText.trim())
    setFreeText('')
  }

  return (
    <div className="w-full max-w-lg mx-auto bg-surface-card border border-text-muted/15 rounded-2xl overflow-hidden shadow-xl animate-scale-in">
      {/* Header */}
      <div className="flex items-center justify-between px-5 py-3 border-b border-text-muted/10">
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-accent animate-pulse" />
          <span className="text-sm font-display font-semibold text-text-primary">Shopping Assistant</span>
        </div>
        <button
          onClick={resetClarify}
          className="p-1.5 rounded-lg text-text-muted hover:text-text-secondary hover:bg-surface transition-colors"
          title="Start over"
        >
          <RotateCcw className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Messages */}
      <div className="p-4 space-y-3 max-h-80 overflow-y-auto">
        {convo.map((msg, i) => (
          <Message key={i} role={msg.role} content={msg.content} />
        ))}
        {isClarifying && <div className="pl-11"><TypingDots /></div>}
      </div>

      {/* Options or input */}
      {!readyToSearch && question && !isClarifying && (
        <div className="px-4 pb-4 space-y-3">
          {question.options?.length > 0 ? (
            <OptionButtons
              options={question.options}
              isMulti={question.is_multiselect}
              onSelect={(ans) => answerQuestion(question.field, ans)}
            />
          ) : (
            <form onSubmit={handleFreeText} className="flex gap-2 pl-11">
              <input
                value={freeText}
                onChange={(e) => setFreeText(e.target.value)}
                placeholder="Type your answer..."
                className="flex-1 bg-surface border border-text-muted/20 rounded-xl px-3 py-2 text-sm text-text-primary placeholder-text-muted outline-none focus:border-accent/50"
                dir="auto"
              />
              <button
                type="submit"
                disabled={!freeText.trim()}
                className="p-2 rounded-xl bg-accent text-surface disabled:opacity-40"
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
          )}
        </div>
      )}

      {readyToSearch && (
        <div className="px-4 pb-4 pl-11">
          <p className="text-sm text-accent font-body">✓ Showing results below ↓</p>
        </div>
      )}
    </div>
  )
}
