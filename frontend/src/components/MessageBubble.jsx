/**
 * MessageBubble.jsx - 单条消息气泡
 * 用户消息靠右（橙色），AI 消息靠左（白色）
 * isStreaming=true 时在末尾显示光标，表示正在输出
 */
import React from 'react'

// 把换行符转成 <br>，简单格式化
function renderContent(text) {
  return text.split('\n').map((line, i) => (
    <React.Fragment key={i}>
      {line}
      {i < text.split('\n').length - 1 && <br />}
    </React.Fragment>
  ))
}

// 格式化时间戳
function formatTime(date) {
  if (!date) return ''
  const d = date instanceof Date ? date : new Date(date)
  return d.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

export default function MessageBubble({ message }) {
  const isUser = message.role === 'user'

  return (
    <div className={`bubble-row ${isUser ? 'bubble-row--user' : 'bubble-row--ai'}`}>
      {/* AI 头像（左侧） */}
      {!isUser && <span className="bubble-avatar">🤖</span>}

      <div className="bubble-content">
        <div className={`bubble ${isUser ? 'bubble--user' : 'bubble--ai'}`}>
          {message.content
            ? renderContent(message.content)
            : !message.isStreaming
              ? <span className="empty-msg">（空消息）</span>
              : null
          }
          {/* 流式输出光标 */}
          {message.isStreaming && <span className="streaming-cursor" />}
        </div>
        <div className={`bubble-time ${isUser ? 'bubble-time--right' : ''}`}>
          {formatTime(message.ts)}
        </div>
      </div>

      {/* 用户头像（右侧） */}
      {isUser && <span className="bubble-avatar bubble-avatar--user">👤</span>}
    </div>
  )
}
