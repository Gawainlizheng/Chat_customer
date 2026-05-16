/**
 * App.jsx - 应用根组件
 * 负责：会话状态管理、SSE 流式接收、消息列表维护
 */
import React, { useState, useEffect, useRef, useCallback } from 'react'
import { v4 as uuidv4 } from 'uuid'
import ChatWindow from './components/ChatWindow.jsx'
import InputBar from './components/InputBar.jsx'
import KnowledgePanel from './components/KnowledgePanel.jsx'

// 从 localStorage 恢复 session_id，保证刷新后历史不丢失
function getOrCreateSessionId() {
  let sid = localStorage.getItem('cs_session_id')
  if (!sid) {
    sid = uuidv4()
    localStorage.setItem('cs_session_id', sid)
  }
  return sid
}

export default function App() {
  const [messages, setMessages] = useState([])     // 消息列表
  const [loading, setLoading] = useState(false)     // 是否正在请求
  const [showKB, setShowKB] = useState(false)       // 是否显示知识库面板
  const sessionId = useRef(getOrCreateSessionId())  // 会话 ID（ref 不会引起重渲染）

  // ── 初始化欢迎语 ─────────────────────────────────────────
  useEffect(() => {
    fetch('/api/chat/welcome')
      .then(r => r.json())
      .then(data => {
        setMessages([{
          id: uuidv4(),
          role: 'assistant',
          content: data.message || '您好亲～我是店小蜜，有什么可以帮到您的呢～😊',
          ts: new Date(),
        }])
      })
      .catch(() => {
        setMessages([{
          id: uuidv4(),
          role: 'assistant',
          content: '您好亲～我是店小蜜，有什么可以帮到您的呢～😊',
          ts: new Date(),
        }])
      })
  }, [])

  // ── 发送消息（含 SSE 流式接收）────────────────────────────
  const sendMessage = useCallback(async (text) => {
    if (!text.trim() || loading) return

    // 追加用户消息
    const userMsg = { id: uuidv4(), role: 'user', content: text, ts: new Date() }
    setMessages(prev => [...prev, userMsg])
    setLoading(true)

    // 为 AI 回复占位（isStreaming 标记，用于显示光标）
    const aiBubbleId = uuidv4()
    setMessages(prev => [...prev, {
      id: aiBubbleId,
      role: 'assistant',
      content: '',
      ts: new Date(),
      isStreaming: true,
    }])

    try {
      const resp = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: text,
          session_id: sessionId.current,
          use_rag: true,
        }),
      })

      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`)
      }

      // ── 读取 SSE 流 ──
      const reader = resp.body.getReader()
      const decoder = new TextDecoder()
      let buf = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buf += decoder.decode(value, { stream: true })
        // SSE 以 \n\n 分隔数据块
        const parts = buf.split('\n\n')
        buf = parts.pop() ?? ''   // 最后一段可能不完整，留到下次处理

        for (const part of parts) {
          const line = part.trim()
          if (!line.startsWith('data:')) continue

          const jsonStr = line.slice(5).trim()
          if (!jsonStr) continue

          try {
            const chunk = JSON.parse(jsonStr)

            if (chunk.content) {
              // 追加内容到 AI 气泡
              setMessages(prev => prev.map(m =>
                m.id === aiBubbleId
                  ? { ...m, content: m.content + chunk.content }
                  : m
              ))
            }

            if (chunk.done) {
              // 完成：移除流式标记
              setMessages(prev => prev.map(m =>
                m.id === aiBubbleId ? { ...m, isStreaming: false } : m
              ))
            }
          } catch (_) {
            // 忽略 JSON 解析错误（心跳包等）
          }
        }
      }
    } catch (err) {
      // 网络错误时在 AI 气泡显示错误提示
      setMessages(prev => prev.map(m =>
        m.id === aiBubbleId
          ? { ...m, content: '网络出错了，请稍后重试哦～', isStreaming: false }
          : m
      ))
    } finally {
      setLoading(false)
    }
  }, [loading])

  // ── 清空会话 ──────────────────────────────────────────────
  const clearChat = useCallback(async () => {
    await fetch(`/api/chat/history/${sessionId.current}`, { method: 'DELETE' })
    // 重新生成 session_id
    const newSid = uuidv4()
    sessionId.current = newSid
    localStorage.setItem('cs_session_id', newSid)
    setMessages([{
      id: uuidv4(),
      role: 'assistant',
      content: '对话已重置，有什么可以帮到您的呢～😊',
      ts: new Date(),
    }])
  }, [])

  return (
    <div className="app-root">
      {/* ── 头部 ── */}
      <header className="app-header">
        <div className="header-left">
          <span className="header-avatar">🛍️</span>
          <div>
            <div className="header-title">店小蜜</div>
            <div className="header-subtitle">
              <span className="online-dot" />
              在线服务中
            </div>
          </div>
        </div>
        <div className="header-right">
          <button
            className={`btn-icon ${showKB ? 'btn-icon--active' : ''}`}
            onClick={() => setShowKB(v => !v)}
            title="知识库管理"
          >
            📚 知识库
          </button>
          <button
            className="btn-icon"
            onClick={clearChat}
            title="清空对话"
          >
            🗑️ 清空
          </button>
        </div>
      </header>

      {/* ── 主体 ── */}
      <div className="app-body">
        <div className="chat-area">
          <ChatWindow messages={messages} loading={loading} />
          <InputBar onSend={sendMessage} disabled={loading} />
        </div>

        {/* 知识库侧边栏（可收起） */}
        {showKB && (
          <div className="kb-sidebar">
            <KnowledgePanel />
          </div>
        )}
      </div>
    </div>
  )
}
