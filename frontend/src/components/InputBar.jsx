/**
 * InputBar.jsx - 底部输入栏
 * 支持 Enter 发送（Shift+Enter 换行）、发送按钮
 */
import React, { useState, useRef, useEffect } from 'react'

// 快捷短语（点击可快速填入）
const QUICK_PHRASES = [
  '我的订单什么时候发货？',
  '如何申请退款？',
  '有优惠券吗？',
  '商品质量有问题怎么办？',
]

export default function InputBar({ onSend, disabled }) {
  const [text, setText] = useState('')
  const [showQuick, setShowQuick] = useState(false)
  const textareaRef = useRef(null)

  // 禁用态解除时自动聚焦
  useEffect(() => {
    if (!disabled) textareaRef.current?.focus()
  }, [disabled])

  const handleSend = () => {
    const trimmed = text.trim()
    if (!trimmed || disabled) return
    onSend(trimmed)
    setText('')
    setShowQuick(false)
    textareaRef.current?.focus()
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="input-bar">
      {/* 快捷短语 */}
      {showQuick && (
        <div className="quick-phrases">
          {QUICK_PHRASES.map(phrase => (
            <button
              key={phrase}
              className="quick-phrase-btn"
              onClick={() => {
                setText(phrase)
                setShowQuick(false)
                textareaRef.current?.focus()
              }}
            >
              {phrase}
            </button>
          ))}
        </div>
      )}

      <div className="input-row">
        {/* 快捷短语触发按钮 */}
        <button
          className="btn-quick-toggle"
          onClick={() => setShowQuick(v => !v)}
          title="常见问题"
        >
          💬
        </button>

        <textarea
          ref={textareaRef}
          className="input-textarea"
          value={text}
          onChange={e => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="输入问题，Enter 发送，Shift+Enter 换行..."
          disabled={disabled}
          rows={1}
        />

        <button
          className={`btn-send ${disabled || !text.trim() ? 'btn-send--disabled' : ''}`}
          onClick={handleSend}
          disabled={disabled || !text.trim()}
        >
          {disabled ? '...' : '发送'}
        </button>
      </div>

      <div className="input-hint">Enter 发送 · Shift+Enter 换行</div>
    </div>
  )
}
