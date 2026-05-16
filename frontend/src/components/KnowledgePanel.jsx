/**
 * KnowledgePanel.jsx - ChromaDB 知识库管理
 * 管理 ChromaDB 中的知识片段，支持查看、搜索、删除、备份
 */
import React, { useState, useEffect } from 'react'

const FILE_ACCEPT = '.pdf,.txt,.md,.xlsx,.xls,.csv'

export default function KnowledgePanel() {
  // ChromaDB 统计信息
  const [stats, setStats] = useState({
    total_chunks: 0,
    total_documents: 0,
    documents: {},
    chroma_size: '0 B',
  })

  // 片段列表
  const [chunks, setChunks] = useState([])
  const [filteredChunks, setFilteredChunks] = useState([])

  // UI 状态
  const [uploading, setUploading] = useState(false)
  const [uploadMsg, setUploadMsg] = useState('')
  const [loading, setLoading] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedDocId, setSelectedDocId] = useState(null)
  const [expandedChunks, setExpandedChunks] = useState(new Set())
  const [testQuery, setTestQuery] = useState('')
  const [testResult, setTestResult] = useState(null)
  const [testing, setTesting] = useState(false)

  // 加载 ChromaDB 统计信息
  const fetchStats = async () => {
    try {
      const r = await fetch('/api/knowledge/chroma/stats')
      const data = await r.json()
      setStats(data)
    } catch (e) {
      console.error('加载统计信息失败:', e)
    }
  }

  // 加载所有片段
  const fetchChunks = async (docId = null) => {
    setLoading(true)
    try {
      const url = docId
        ? `/api/knowledge/chroma/chunks?doc_id=${docId}`
        : '/api/knowledge/chroma/chunks'
      const r = await fetch(url)
      const data = await r.json()
      setChunks(data.chunks || [])
      setFilteredChunks(data.chunks || [])
    } catch (e) {
      console.error('加载片段失败:', e)
      setChunks([])
      setFilteredChunks([])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchStats()
    fetchChunks()
    // 每 30 秒刷新一次统计信息（避免频繁加载嵌入模型）
    const interval = setInterval(fetchStats, 30000)
    return () => clearInterval(interval)
  }, [])

  // 上传文件
  const handleUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return

    setUploading(true)
    setUploadMsg('上传中...')

    const form = new FormData()
    form.append('file', file)

    try {
      const r = await fetch('/api/knowledge/upload', { method: 'POST', body: form })
      const data = await r.json()

      if (data.success) {
        setUploadMsg(`✅ ${data.message}`)
        // 上传成功后刷新数据
        setTimeout(() => {
          fetchStats()
          fetchChunks()
        }, 1000)
      } else {
        setUploadMsg(`❌ 上传失败：${data.detail || data.message}`)
      }
    } catch (err) {
      setUploadMsg(`❌ 网络错误：${err.message}`)
    } finally {
      setUploading(false)
      e.target.value = ''
      setTimeout(() => setUploadMsg(''), 4000)
    }
  }

  // 删除单个片段
  const handleDeleteChunk = async (chunkId) => {
    if (!window.confirm('确认删除此片段？')) return
    try {
      await fetch(`/api/knowledge/chroma/chunk/${chunkId}`, { method: 'DELETE' })
      fetchChunks(selectedDocId)
      fetchStats()
    } catch (e) {
      alert('删除失败：' + e.message)
    }
  }

  // 删除整个文档
  const handleDeleteDocument = async (docId, filename) => {
    if (!window.confirm(`确认删除「${filename}」的所有片段？此操作不可撤销。`)) return
    try {
      await fetch(`/api/knowledge/chroma/document/${docId}`, { method: 'DELETE' })
      setSelectedDocId(null)
      fetchStats()
      fetchChunks()
    } catch (e) {
      alert('删除失败：' + e.message)
    }
  }

  // 搜索片段
  const handleSearch = (query) => {
    setSearchQuery(query)
    if (!query.trim()) {
      setFilteredChunks(chunks)
    } else {
      const q = query.toLowerCase()
      const filtered = chunks.filter(chunk =>
        chunk.content.toLowerCase().includes(q) ||
        chunk.metadata?.filename?.toLowerCase().includes(q)
      )
      setFilteredChunks(filtered)
    }
  }

  // 切换片段展开
  const toggleChunkExpand = (chunkId) => {
    const newExpanded = new Set(expandedChunks)
    if (newExpanded.has(chunkId)) {
      newExpanded.delete(chunkId)
    } else {
      newExpanded.add(chunkId)
    }
    setExpandedChunks(newExpanded)
  }

  // 备份 ChromaDB
  const handleBackup = async () => {
    try {
      const r = await fetch('/api/knowledge/chroma/backup', { method: 'POST' })
      const data = await r.json()
      if (data.success) {
        alert(`✅ 备份成功\n文件: ${data.backup_file}`)
      }
    } catch (e) {
      alert('备份失败：' + e.message)
    }
  }

  // 导出 ChromaDB
  const handleExport = async () => {
    try {
      const r = await fetch('/api/knowledge/chroma/export', { method: 'POST' })
      const data = await r.json()
      if (data.success) {
        alert(`✅ 导出成功\n文件: ${data.export_file}`)
      }
    } catch (e) {
      alert('导出失败：' + e.message)
    }
  }

  // 检索测试
  const handleTest = async () => {
    if (!testQuery.trim()) return
    setTesting(true)
    setTestResult(null)
    try {
      const r = await fetch('/api/knowledge/retrieve/test', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: testQuery, top_k: 3 }),
      })
      const data = await r.json()
      setTestResult(data)
    } catch (_) {
      setTestResult({ error: '检索失败' })
    } finally {
      setTesting(false)
    }
  }

  return (
    <div className="kb-panel">
      <h3 className="kb-panel-title">📚 ChromaDB 知识库</h3>

      {/* ── 统计信息 ── */}
      <div className="kb-stats">
        <div className="kb-stat-item">
          <span className="kb-stat-label">文档数</span>
          <span className="kb-stat-value">{stats.total_documents}</span>
        </div>
        <div className="kb-stat-item">
          <span className="kb-stat-label">片段数</span>
          <span className="kb-stat-value">{stats.total_chunks}</span>
        </div>
        <div className="kb-stat-item">
          <span className="kb-stat-label">大小</span>
          <span className="kb-stat-value" style={{ fontSize: '12px' }}>{stats.chroma_size}</span>
        </div>
      </div>

      {/* ── 上传区域 ── */}
      <div className="kb-upload-area">
        <p className="kb-upload-hint">
          支持 PDF / TXT / MD / Excel / CSV
        </p>
        <label className={`btn-upload ${uploading ? 'btn-upload--disabled' : ''}`}>
          {uploading ? '上传中...' : '+ 上传文件'}
          <input
            type="file"
            accept={FILE_ACCEPT}
            hidden
            onChange={handleUpload}
            disabled={uploading}
          />
        </label>
        {uploadMsg && (
          <p className={`upload-msg ${uploadMsg.startsWith('✅') ? 'upload-msg--ok' : 'upload-msg--err'}`}>
            {uploadMsg}
          </p>
        )}
      </div>

      {/* ── 管理工具 ── */}
      <div className="kb-tools">
        <button className="btn-tool" onClick={handleBackup} title="备份 ChromaDB">
          💾 备份
        </button>
        <button className="btn-tool" onClick={handleExport} title="导出为 JSON">
          📥 导出
        </button>
        <button className="btn-tool" onClick={() => { setSelectedDocId(null); fetchChunks() }} title="刷新">
          🔄 刷新
        </button>
      </div>

      {/* ── 文档列表 ── */}
      <div className="kb-doc-list">
        <div className="kb-list-header">
          知识库文档
          <span className="kb-doc-count">{stats.total_documents}</span>
        </div>

        {stats.total_documents === 0 ? (
          <p className="kb-empty">暂无文档，请先上传知识库文件</p>
        ) : (
          Object.entries(stats.documents).map(([docId, doc]) => (
            <div key={docId} className="kb-doc-item">
              <div className="kb-doc-icon">
                {doc.source_type === 'pdf' ? '📄' : doc.source_type === 'excel' ? '📊' : '📝'}
              </div>
              <div className="kb-doc-info">
                <div className="kb-doc-name" title={doc.filename}>{doc.filename}</div>
                <div className="kb-doc-meta">
                  {doc.chunks_count} 片段 · {new Date(doc.upload_time).toLocaleDateString('zh-CN')}
                </div>
              </div>
              <div className="kb-doc-actions">
                <button
                  className="btn-view"
                  onClick={() => {
                    setSelectedDocId(selectedDocId === docId ? null : docId)
                    if (selectedDocId !== docId) {
                      fetchChunks(docId)
                    }
                  }}
                  title="查看片段"
                >
                  👁
                </button>
                <button
                  className="btn-delete"
                  onClick={() => handleDeleteDocument(docId, doc.filename)}
                  title="删除"
                >
                  🗑
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      {/* ── 片段列表 ── */}
      {selectedDocId && (
        <div className="kb-chunks-area">
          <div className="kb-list-header">
            知识片段
            <span className="kb-doc-count">{filteredChunks.length}</span>
          </div>

          {/* 搜索框 */}
          <input
            className="kb-search-input"
            placeholder="搜索片段内容..."
            value={searchQuery}
            onChange={e => handleSearch(e.target.value)}
          />

          {/* 片段列表 */}
          {loading ? (
            <p className="kb-empty">加载中...</p>
          ) : filteredChunks.length === 0 ? (
            <p className="kb-empty">暂无片段</p>
          ) : (
            filteredChunks.map(chunk => (
              <div key={chunk.id} className="kb-chunk-item">
                <div className="kb-chunk-header">
                  <button
                    className="btn-expand"
                    onClick={() => toggleChunkExpand(chunk.id)}
                  >
                    {expandedChunks.has(chunk.id) ? '▼' : '▶'}
                  </button>
                  <span className="kb-chunk-preview">
                    {chunk.content.substring(0, 60)}...
                  </span>
                  <button
                    className="btn-delete-chunk"
                    onClick={() => handleDeleteChunk(chunk.id)}
                    title="删除此片段"
                  >
                    ✕
                  </button>
                </div>
                {expandedChunks.has(chunk.id) && (
                  <div className="kb-chunk-content">
                    <p>{chunk.content}</p>
                    <div className="kb-chunk-meta">
                      <small>索引: {chunk.metadata?.chunk_index} | ID: {chunk.id}</small>
                    </div>
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {/* ── 检索测试 ── */}
      <div className="kb-test-area">
        <div className="kb-list-header">检索测试</div>
        <input
          className="kb-test-input"
          placeholder="输入测试问题..."
          value={testQuery}
          onChange={e => setTestQuery(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && handleTest()}
        />
        <button
          className="btn-test"
          onClick={handleTest}
          disabled={testing || !testQuery.trim()}
        >
          {testing ? '检索中...' : '测试检索'}
        </button>

        {testResult && (
          <div className="kb-test-result">
            {testResult.error ? (
              <p className="upload-msg--err">{testResult.error}</p>
            ) : (
              <>
                <p>命中 {testResult.retrieved_count} 条</p>
                {testResult.chunks.map((c, i) => (
                  <div key={i} className="kb-test-chunk">
                    <span className="kb-chunk-idx">{i + 1}</span>
                    {c}
                  </div>
                ))}
              </>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
