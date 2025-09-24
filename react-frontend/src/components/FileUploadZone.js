import React, { useState, useCallback } from 'react';
import { 
  Upload, 
  FileText, 
  X, 
  CheckCircle, 
  AlertCircle, 
  FileImage,
  File,
  Paperclip,
  Cloud,
  HardDrive
} from 'lucide-react';

const FileUploadZone = ({ onUpload, isUploading, uploadProgress }) => {
  const [dragActive, setDragActive] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [uploadResults, setUploadResults] = useState([]);

  const handleDrag = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const files = Array.from(e.dataTransfer.files);
      handleFiles(files);
    }
  }, []);

  const handleFiles = (files) => {
    const validFiles = files.filter(file => {
      const validTypes = ['application/pdf', 'text/plain', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
      const maxSize = 100 * 1024 * 1024; // 100MB
      return validTypes.includes(file.type) && file.size <= maxSize;
    });

    if (validFiles.length !== files.length) {
      alert('Some files were rejected. Please upload only PDF, TXT, or DOCX files under 100MB.');
    }

    setSelectedFiles(prev => [...prev, ...validFiles.map(file => ({
      file,
      id: Math.random().toString(36).substr(2, 9),
      status: 'pending'
    }))]);
  };

  const removeFile = (id) => {
    setSelectedFiles(prev => prev.filter(f => f.id !== id));
  };

  const uploadFiles = async () => {
    const filesToUpload = selectedFiles.filter(f => f.status === 'pending');
    
    for (const fileObj of filesToUpload) {
      try {
        // Update status to uploading
        setSelectedFiles(prev => prev.map(f => 
          f.id === fileObj.id ? { ...f, status: 'uploading' } : f
        ));

        await onUpload([fileObj.file]);

        // Update status to success
        setSelectedFiles(prev => prev.map(f => 
          f.id === fileObj.id ? { ...f, status: 'success' } : f
        ));

        setUploadResults(prev => [...prev, {
          filename: fileObj.file.name,
          status: 'success',
          message: 'Upload successful!'
        }]);

      } catch (error) {
        // Update status to error
        setSelectedFiles(prev => prev.map(f => 
          f.id === fileObj.id ? { ...f, status: 'error', error: error.message } : f
        ));

        setUploadResults(prev => [...prev, {
          filename: fileObj.file.name,
          status: 'error',
          message: error.message
        }]);
      }
    }
  };

  const clearCompleted = () => {
    setSelectedFiles(prev => prev.filter(f => f.status === 'pending' || f.status === 'uploading'));
    setUploadResults([]);
  };

  const getFileIcon = (file) => {
    if (file.type === 'application/pdf') return <FileText size={24} className="file-icon pdf" />;
    if (file.type === 'text/plain') return <File size={24} className="file-icon txt" />;
    if (file.type.includes('word')) return <FileImage size={24} className="file-icon doc" />;
    return <File size={24} className="file-icon default" />;
  };

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'success':
        return <CheckCircle size={20} className="status-icon success" />;
      case 'error':
        return <AlertCircle size={20} className="status-icon error" />;
      case 'uploading':
        return <div className="uploading-spinner"></div>;
      default:
        return <Paperclip size={20} className="status-icon pending" />;
    }
  };

  return (
    <div className="upload-zone-container">
      <div 
        className={`upload-dropzone ${dragActive ? 'drag-active' : ''}`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        <div className="upload-content">
          <div className="upload-icon-container">
            <Cloud size={48} className="cloud-icon" />
            <Upload size={24} className="upload-icon" />
          </div>
          
          <div className="upload-text">
            <h3>Upload Documents</h3>
            <p>Drag and drop files here, or click to browse</p>
            <div className="upload-specs">
              <span>PDF, TXT, DOCX • Max 100MB per file</span>
            </div>
          </div>

          <input
            type="file"
            multiple
            accept=".pdf,.txt,.docx"
            onChange={(e) => handleFiles(Array.from(e.target.files))}
            className="file-input"
            id="file-upload"
          />
          
          <label htmlFor="file-upload" className="browse-btn">
            <HardDrive size={20} />
            Browse Files
          </label>
        </div>
      </div>

      {selectedFiles.length > 0 && (
        <div className="selected-files">
          <div className="files-header">
            <h4>Selected Files ({selectedFiles.length})</h4>
            <div className="files-actions">
              {selectedFiles.some(f => f.status === 'pending') && (
                <button 
                  className="upload-all-btn"
                  onClick={uploadFiles}
                  disabled={isUploading}
                >
                  <Upload size={16} />
                  Upload All
                </button>
              )}
              {selectedFiles.some(f => f.status !== 'pending' && f.status !== 'uploading') && (
                <button 
                  className="clear-btn"
                  onClick={clearCompleted}
                >
                  Clear Completed
                </button>
              )}
            </div>
          </div>

          <div className="files-list">
            {selectedFiles.map((fileObj) => (
              <div key={fileObj.id} className={`file-item ${fileObj.status}`}>
                <div className="file-info">
                  {getFileIcon(fileObj.file)}
                  <div className="file-details">
                    <div className="file-name">{fileObj.file.name}</div>
                    <div className="file-meta">
                      {formatFileSize(fileObj.file.size)} • 
                      {fileObj.file.type.split('/').pop().toUpperCase()}
                    </div>
                  </div>
                </div>

                <div className="file-status">
                  {getStatusIcon(fileObj.status)}
                  {fileObj.status === 'uploading' && uploadProgress > 0 && (
                    <div className="progress-bar mini">
                      <div 
                        className="progress-fill"
                        style={{ width: `${uploadProgress}%` }}
                      ></div>
                    </div>
                  )}
                </div>

                {fileObj.status === 'pending' && (
                  <button
                    className="remove-file-btn"
                    onClick={() => removeFile(fileObj.id)}
                  >
                    <X size={16} />
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {uploadResults.length > 0 && (
        <div className="upload-results">
          <h4>Upload Results</h4>
          {uploadResults.map((result, index) => (
            <div key={index} className={`result-item ${result.status}`}>
              {result.status === 'success' ? (
                <CheckCircle size={16} className="result-icon" />
              ) : (
                <AlertCircle size={16} className="result-icon" />
              )}
              <span className="result-text">
                <strong>{result.filename}</strong>: {result.message}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default FileUploadZone;