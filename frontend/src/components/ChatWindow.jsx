/**
 * ChatWindow.jsx - 消息列表区域
 * 渲染所有消息气泡，新消息时自动滚到底部
 */
import React, { useEffect, useRef } from 'react'
import MessageBubble from './MessageBubble.jsx'

export default function ChatWindow({ messages, loading }) {
  const bottomRef = useRef(null)

  // 每次消息更新后自动滚到底部
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  return (
    <div className="chat-window">
      <div className="messages-list">
        {messages.map(msg => (
          <MessageBubble key={msg.id} message={msg} />
        ))}

        {/* 打字中 loading 动画（AI 气泡还未开始内容时） */}
        {loading && messages[messages.length - 1]?.role !== 'assistant' && (
          <div className="bubble-row bubble-row--ai">
            <span className="bubble-avatar">🤖</span>
            <div className="bubble bubble--ai">
              <span className="typing-dots">
                <span /><span /><span />
              </span>
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>
    </div>
  )
}
