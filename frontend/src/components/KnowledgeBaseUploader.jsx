/**
 * components/KnowledgeBaseUploader.jsx
 * ──────────────────────────────────────
 * Upload documents to the knowledge base + view / delete existing ones.
 * Supports PDF, DOCX, TXT, CSV (FAQ sheets).
 */
import React, { useState, useEffect, useRef } from 'react';
import { Upload, Trash2, FileText, CheckCircle, AlertCircle, RefreshCw, CloudUpload } from 'lucide-react';
import { adminApi } from '../services/api';

const FILE_ICONS = { pdf: '📄', docx: '📝', txt: '📃', csv: '📊' };

function StatusBadge({ status }) {
  const map = {
    ready:      { cls: 'badge-success', label: 'Ready',      icon: <CheckCircle size={10} /> },
    processing: { cls: 'badge-warning', label: 'Processing', icon: <RefreshCw size={10} style={{ animation: 'spin 1s linear infinite' }} /> },
    error:      { cls: 'badge-danger',  label: 'Error',      icon: <AlertCircle size={10} /> },
  };
  const s = map[status] || map.processing;
  return <span className={`badge ${s.cls}`}>{s.icon} {s.label}</span>;
}

export default function KnowledgeBaseUploader({ token }) {
  const [documents, setDocuments] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState(null);
  const [uploadSuccess, setUploadSuccess] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [deleting, setDeleting] = useState(null);
  const fileInputRef = useRef(null);

  function loadDocuments() {
    adminApi.getDocuments(token)
      .then(setDocuments)
      .catch(console.error);
  }

  useEffect(() => { loadDocuments(); }, [token]);

  async function handleUpload(file) {
    if (!file) return;
    const ext = file.name.split('.').pop().toLowerCase();
    if (!['pdf', 'docx', 'txt', 'csv'].includes(ext)) {
      setUploadError(`File type .${ext} is not supported. Please upload PDF, DOCX, TXT, or CSV.`);
      return;
    }
    if (file.size > 20 * 1024 * 1024) {
      setUploadError('File too large. Maximum size is 20 MB.');
      return;
    }

    setUploading(true);
    setUploadError(null);
    setUploadSuccess(null);

    try {
      const doc = await adminApi.uploadDocument(token, file);
      setUploadSuccess(`"${doc.filename}" uploaded successfully — ${doc.chunk_count} knowledge chunks indexed.`);
      loadDocuments();
    } catch (err) {
      setUploadError(err.message);
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  }

  async function handleDelete(docId, filename) {
    if (!window.confirm(`Delete "${filename}"? This will remove all its knowledge chunks.`)) return;
    setDeleting(docId);
    try {
      await adminApi.deleteDocument(token, docId);
      loadDocuments();
    } catch (err) {
      alert('Delete failed: ' + err.message);
    } finally {
      setDeleting(null);
    }
  }

  const totalChunks = documents.filter(d => d.status === 'ready').reduce((s, d) => s + d.chunk_count, 0);

  return (
    <div style={{ padding: '28px', overflowY: 'auto', height: '100%' }}>
      <div style={{ maxWidth: '820px' }}>
        <h2 style={{ fontSize: '20px', fontWeight: 700, marginBottom: '6px' }}>Knowledge Base</h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: '13.5px', marginBottom: '24px' }}>
          Upload documents your AI will use to answer customer questions. Supports PDF, DOCX, TXT, and CSV (FAQ format: Question, Answer columns).
        </p>

        {/* Stats */}
        <div style={{ display: 'flex', gap: '12px', marginBottom: '24px' }}>
          {[
            { label: 'Documents', value: documents.length },
            { label: 'Knowledge Chunks', value: totalChunks.toLocaleString() },
            { label: 'Ready', value: documents.filter(d => d.status === 'ready').length },
          ].map(stat => (
            <div key={stat.label} className="stat-card" style={{ flex: 1, padding: '14px 18px', gap: '4px' }}>
              <div className="stat-label">{stat.label}</div>
              <div className="stat-value" style={{ fontSize: '22px' }}>{stat.value}</div>
            </div>
          ))}
        </div>

        {/* Upload zone */}
        <div
          onDragEnter={e => { e.preventDefault(); setIsDragging(true); }}
          onDragLeave={e => { e.preventDefault(); setIsDragging(false); }}
          onDragOver={e => e.preventDefault()}
          onDrop={e => {
            e.preventDefault();
            setIsDragging(false);
            const file = e.dataTransfer.files[0];
            if (file) handleUpload(file);
          }}
          onClick={() => !uploading && fileInputRef.current?.click()}
          style={{
            border: `2px dashed ${isDragging ? 'var(--accent)' : 'var(--border-light)'}`,
            borderRadius: 'var(--radius-lg)', padding: '36px 24px',
            textAlign: 'center', cursor: uploading ? 'not-allowed' : 'pointer',
            background: isDragging ? 'var(--accent-dim)' : 'var(--bg-card)',
            transition: 'all 0.2s', marginBottom: '16px',
          }}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx,.txt,.csv"
            style={{ display: 'none' }}
            onChange={e => handleUpload(e.target.files[0])}
          />

          {uploading ? (
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' }}>
              <div className="spinner" style={{ width: '32px', height: '32px', borderWidth: '3px' }} />
              <p style={{ color: 'var(--text-secondary)', fontSize: '14px' }}>
                Processing document and indexing knowledge chunks…
              </p>
            </div>
          ) : (
            <>
              <CloudUpload size={36} color="var(--text-muted)" style={{ marginBottom: '12px' }} />
              <p style={{ fontSize: '15px', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '5px' }}>
                Drop a file here or click to upload
              </p>
              <p style={{ fontSize: '12.5px', color: 'var(--text-muted)' }}>
                PDF · DOCX · TXT · CSV (FAQ format) · Max 20 MB
              </p>
            </>
          )}
        </div>

        {/* Feedback banners */}
        {uploadSuccess && (
          <div className="fade-in" style={{
            display: 'flex', alignItems: 'flex-start', gap: '10px',
            background: 'var(--success-dim)', border: '1px solid rgba(16,185,129,0.3)',
            borderRadius: 'var(--radius-sm)', padding: '12px 14px', marginBottom: '14px',
            fontSize: '13px', color: 'var(--success)',
          }}>
            <CheckCircle size={15} style={{ flexShrink: 0, marginTop: '1px' }} />
            {uploadSuccess}
          </div>
        )}
        {uploadError && (
          <div className="fade-in" style={{
            display: 'flex', alignItems: 'flex-start', gap: '10px',
            background: 'var(--danger-dim)', border: '1px solid rgba(239,68,68,0.3)',
            borderRadius: 'var(--radius-sm)', padding: '12px 14px', marginBottom: '14px',
            fontSize: '13px', color: 'var(--danger)',
          }}>
            <AlertCircle size={15} style={{ flexShrink: 0, marginTop: '1px' }} />
            {uploadError}
          </div>
        )}

        {/* Document list */}
        {documents.length > 0 && (
          <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 'var(--radius-lg)', overflow: 'hidden' }}>
            <div style={{ padding: '14px 18px', borderBottom: '1px solid var(--border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)' }}>
                Uploaded Documents
              </span>
              <button className="btn btn-ghost btn-sm" onClick={loadDocuments} title="Refresh">
                <RefreshCw size={13} />
              </button>
            </div>

            <div>
              {documents.map((doc, i) => (
                <div key={doc.id} style={{
                  display: 'flex', alignItems: 'center', gap: '12px',
                  padding: '13px 18px',
                  borderBottom: i < documents.length - 1 ? '1px solid var(--border)' : 'none',
                  transition: 'background 0.15s',
                }}
                onMouseEnter={e => e.currentTarget.style.background = 'var(--bg-hover)'}
                onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
                >
                  <span style={{ fontSize: '20px' }}>{FILE_ICONS[doc.file_type] || '📄'}</span>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontWeight: 500, fontSize: '13.5px', color: 'var(--text-primary)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {doc.filename}
                    </div>
                    <div style={{ fontSize: '11.5px', color: 'var(--text-muted)', marginTop: '2px' }}>
                      {doc.chunk_count} chunks · {new Date(doc.created_at).toLocaleDateString()}
                    </div>
                  </div>
                  <StatusBadge status={doc.status} />
                  <button
                    onClick={() => handleDelete(doc.id, doc.filename)}
                    disabled={deleting === doc.id}
                    className="btn btn-danger btn-sm btn-icon"
                    title="Delete document"
                  >
                    {deleting === doc.id
                      ? <div className="spinner" style={{ width: '13px', height: '13px' }} />
                      : <Trash2 size={13} />
                    }
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {documents.length === 0 && !uploading && (
          <div style={{ textAlign: 'center', color: 'var(--text-muted)', fontSize: '13px', paddingTop: '8px' }}>
            No documents uploaded yet. Upload your first knowledge base file above.
          </div>
        )}
      </div>
    </div>
  );
}
