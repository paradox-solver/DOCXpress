let LOG_LEVEL = 'DEBUG'; // The only control switch：Change to 'INFO', 'WARN', 'ERROR' or 'SILENT' to close the corresponding log

const logger = {
  debug: (...args) => LOG_LEVEL === 'DEBUG' && console.log('[DEBUG]', ...args),
  info: (...args) => (LOG_LEVEL === 'DEBUG' || LOG_LEVEL === 'INFO') && console.info('[INFO]', ...args),
  warn: (...args) => LOG_LEVEL !== 'ERROR' && LOG_LEVEL !== 'SILENT' && console.warn('[WARN]', ...args),
  error: (...args) => LOG_LEVEL !== 'SILENT' && console.error('[ERROR]', ...args)
};
/**
 * DOCXPress Editor JavaScript
 */

class DocxEditor {
    constructor() {
        this.sessionId = window.docxSession?.id;
        this.changes = window.docxSession?.changes || {};
        this.originalContent = window.docxSession?.originalContent || {};
        this.initializeEventListeners();
    }

    initializeEventListeners() {
        // Monitor content modifications in all editable areas
        document.addEventListener('input', (e) => {
            if (e.target.classList.contains('editable-run')) {
                this.handleRunChange(e.target);
            }
        });

        // Listen for lost focus events，Standardized content
        document.addEventListener('focusout', (e) => {
            if (e.target.classList.contains('editable-run')) {
                this.normalizeRunContent(e.target);
            }
        });
    }

    updateContainerChanges(container) {
        if (!container.id) {
            logger.warn("Container does notID:", container);
            return;
        }
        
        const newText = this.collectContainerText(container);
        const originalText = container.dataset.originalText || '';
        
        if (newText !== originalText) {
            this.changes[container.id] = newText;
            container.classList.add('modified');
        } else {
            delete this.changes[container.id];
            container.classList.remove('modified');
        }
    }

    collectContainerText(container) {
        const runs = container.querySelectorAll('.editable-run');
        let text = '';
        
        runs.forEach(run => {
            text += run.textContent || '';
        });
        
        return text.trim();
    }

    handleRunChange(runElement) {
        const container = runElement.closest('.editable-area, .editable-cell');
        if (!container) return;
        
        const containerId = container.id;
        if (!containerId) return;
        
        logger.debug(`🔍 handleRunChangecalled，container: ${containerId}`);
        
        // Get all the contents in the containerruncurrent status
        const runs = container.querySelectorAll('.editable-run');
        const runChanges = {};
        
        // 1. collect allrunthe current text of
        runs.forEach(run => {
            const runId = run.dataset.runId;
            if (runId) {
                // usetextContent（Preserve spaces and formatting）
                runChanges[runId] = run.textContent || '';
            }
        });
        
        logger.debug(`📝 ${containerId} of allrunstate:`, runChanges);
        
        // 2. Save as two-layer structure
        // Notice：even if there is only onerunchange，Also save allruncurrent status
        this.changes[containerId] = runChanges;
        
        // 3. Mark container as modified
        container.classList.add('modified');
        
        // 4. debug output
        logger.debug(`📊 currently completechangesstructure:`);
        logger.debug(JSON.stringify(this.changes, null, 2));
    }

    // Collect everything in the containerrunthe text of
    collectContainerText(container) {
        const runs = container.querySelectorAll('.editable-run');
        let text = '';
        
        runs.forEach(run => {
            text += run.textContent;
        });
        
        return text.trim();
    }

    normalizeRunContent(runElement) {
        // standardizationruncontent（Remove extra spaces and line breaks）
        const text = runElement.textContent.replace(/\s+/g, ' ').trim();
        runElement.textContent = text;
    }


    handleContentChange(element) {
        // ⚠️ in the case ofrunelement，Return directly（Depend onhandleRunChangedeal with）
        if (element.classList.contains('editable-run')) {
            return;  // Not processed，lethandleRunChangedeal with
        }
        
        // Condition2：Norunelement（There should beid）
        const elementId = element.id;
        if (!elementId) {
            logger.warn("Norunelement but noID，neglect:", element);
            return;
        }
        
        // original logic...
        let newText = '';
        const runs = element.querySelectorAll('.editable-run, .docx-run');
        
        if (runs.length > 0) {
            runs.forEach(run => {
                newText += run.textContent || '';
            });
            newText = newText.trim();
        } else {
            newText = element.innerText.trim();
        }
        
        const originalText = element.dataset.originalText || '';
        
        if (newText !== originalText) {
            this.changes[elementId] = newText;
            element.classList.add('modified');
        } else {
            delete this.changes[elementId];
            element.classList.remove('modified');
        }
    }

    normalizeContent(element) {
        // Standardized content（Remove extra spaces and newlines）
        const text = element.innerText.replace(/\s+/g, ' ').trim();
        element.innerText = text;
    }

    async saveChanges() {
        if (Object.keys(this.changes).length === 0) {
            this.showStatus('No changes need to be saved', 'warning');
            return;
        }
        
        // debug output - Make sure it is a two-layer structure
        logger.debug('💾 ready to savechangesstructure:');
        let isTwoLevel = true;
        for (const [containerId, value] of Object.entries(this.changes)) {
            if (typeof value !== 'object' || value === null) {
                logger.error(`❌ ${containerId} Not an object，yes: ${typeof value}`);
                isTwoLevel = false;
            }
        }
        
        if (!isTwoLevel) {
            logger.error('❌ changesNot a two-tier structure！');
            this.showStatus('Save failed：Data structure error', 'error');
            return;
        }
        
        logger.debug(JSON.stringify(this.changes, null, 2));
        
        try {
            this.showStatus('Saving changes...', 'info');
            
            const response = await fetch('/api/save', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    changes: this.changes,
                    session_id: this.sessionId
                })
            });

            const result = await response.json();

            if (result.status === 'success') {
                this.showStatus(`✅ ${result.message}`, 'success');
                
                // ✅ Update eachrunoforiginalRunText
                for (const [containerId, runChanges] of Object.entries(this.changes)) {
                    const container = document.getElementById(containerId);
                    if (!container) continue;
                    
                    // Update each containerrunthe original text of
                    const runs = container.querySelectorAll('.editable-run');
                    runs.forEach(run => {
                        const runId = run.dataset.runId;
                        if (runId && runId in runChanges) {
                            run.dataset.originalRunText = runChanges[runId];
                        }
                    });
                    
                    // Update the original text of the container（Optional）
                    const allText = Object.values(runChanges).join('');
                    container.dataset.originalText = allText.trim();
                    container.classList.remove('modified');
                }
                
                // Clear local modification history
                this.changes = {};
                
                logger.debug('💾 Saved successfully，The current modification record has been cleared');
            } else {
                this.showStatus(`❌ ${result.message}`, 'error');
            }
        } catch (error) {
            logger.error('Save failed:', error);
            this.showStatus('❌ Save failed: network error', 'error');
        }
    }

    resetForm() {
        if (confirm('Are you sure you want to reset all changes?？This will restore everything to its original state.')) {
            // Reset all editable areas
            document.querySelectorAll('[contenteditable="true"]').forEach(element => {
                const originalText = element.dataset.originalText || '';
                element.innerText = originalText;
                element.classList.remove('modified');
                element.dataset.modified = 'false';
            });

            this.changes = {};
            this.showStatus('✅ All edits have been reset', 'success');
        }
    }

    async exportDocument(format = 'docx') {
        try {
            this.showStatus(`Generating ${format.toUpperCase()} document...`, 'info');
            
            // Save current changes first
            if (Object.keys(this.changes).length > 0) {
                await this.saveChanges();
            }

            // Simple fetch approach for both formats
            const response = await fetch(`/api/export/${this.sessionId}?format=${format}`);
            
            if (!response.ok) {
                throw new Error(`Export failed: ${response.statusText}`);
            }

            // Get filename from Content-Disposition or use default
            const contentDisposition = response.headers.get('content-disposition');
            let filename = `document.${format}`;
            
            if (contentDisposition) {
                const match = contentDisposition.match(/filename="?([^"]+)"?/);
                if (match) filename = match[1];
            }

            // Create download
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);

            this.showStatus(`✅ ${format.toUpperCase()} export successful`, 'success');
            
        } catch (error) {
            logger.error(`${format.toUpperCase()} export failed:`, error);
            this.showStatus(`❌ ${format.toUpperCase()} export failed`, 'error');
        }
    }

    async exportToDocx() {
        try {
            await this.exportDocument('docx');
            
        } catch (error) {
            logger.error('Export failed:', error);
            this.showStatus('❌ DOCXExport failed', 'error');
        }
    }

    async exportToPDF() {
        try {
            await this.exportDocument('pdf');
        } catch (error) {
            logger.error('PDF export failed:', error);
            this.showStatus(`❌ PDF export failed: ${error.message}`, 'error');
        }
    }

    enableAllEditing() {
        if (!confirm('Forcing editing functionality may break document formatting. Are you sure you want to continue?？')) {
            return;
        }

        logger.debug('🔓 Force all editing features to be enabled...');
        
        const allElements = document.querySelectorAll('.readonly-area, .readonly-cell');
        allElements.forEach(element => {
            if (!element.hasAttribute('contenteditable')) {
                element.setAttribute('contenteditable', 'true');
                element.classList.add('editable-cell');
                element.classList.remove('readonly-area', 'readonly-cell');
                element.dataset.originalText = element.innerText;
                logger.debug('✅ Enable editing:', element.id);
            }
        });
        
        this.showStatus('🔓 All editing features have been forced on', 'warning');
    }

    showStatus(message, type = 'info', timeout = 3000) {
        const statusContainer = document.getElementById('status');
        
        // Remove existing status message
        const existingStatus = statusContainer.querySelector('.status');
        if (existingStatus) {
            existingStatus.remove();
        }
        
        // Create new status message
        const statusDiv = document.createElement('div');
        statusDiv.className = `status ${type}`;
        statusDiv.innerHTML = message;
        statusContainer.appendChild(statusDiv);
        
        // auto-hide
        if (timeout > 0) {
            setTimeout(() => {
                if (statusDiv.parentNode === statusContainer) {
                    statusDiv.remove();
                }
            }, timeout);
        }
        
        return statusDiv;
    }

    // exist DocxEditor Add new method to class
    async returnToHome() {
        const hasUnsavedChanges = Object.keys(this.changes).length > 0;
        
        if (hasUnsavedChanges) {
            // Ask users what to do with unsaved changes
            const userChoice = await this.showUnsavedChangesDialog();
            
            if (userChoice === 'save') {
                // Save changes
                await this.saveChanges();
                // Wait a short while for the user to see a successful save message
                await new Promise(resolve => setTimeout(resolve, 1000));
            } else if (userChoice === 'discard') {
                // Abandon changes. continue directly
            } else {
                // Cancel return
                return;
            }
        }
        
        // It is now safe to return to the homepage（/editor -> /）
        window.location.href = '/';
    }

    // Modify dialog box content. Explicitly state that the template will be retained
    async showUnsavedChangesDialog() {
        return new Promise((resolve) => {
            const dialog = document.createElement('div');
            dialog.className = 'unsaved-changes-dialog';
            dialog.innerHTML = `
                <div class="dialog-overlay"></div>
                <div class="dialog-content">
                    <h3>⚠️ Return to homepage to confirm</h3>
                    <p>you have ${Object.keys(this.changes).length} The changes have not been saved.</p>
                    <p>You can return to the home page at any time through"Edit existing document"Continue editing.</p>
                    <div class="dialog-actions">
                        <button class="btn btn-primary" id="saveAndReturn">💾 Save and return to homepage</button>
                        <button class="btn btn-warning" id="discardAndReturn">🗑️ Discard changes and return</button>
                        <button class="btn btn-secondary" id="cancelReturn">Cancel</button>
                    </div>
                </div>
            `;
            
            document.body.appendChild(dialog);
            
            // Bind button event
            document.getElementById('saveAndReturn').onclick = () => {
                document.body.removeChild(dialog);
                resolve('save');
            };
            
            document.getElementById('discardAndReturn').onclick = () => {
                document.body.removeChild(dialog);
                resolve('discard');
            };
            
            document.getElementById('cancelReturn').onclick = () => {
                document.body.removeChild(dialog);
                resolve('cancel');
            };
        });
    }

    async showUnsavedChangesDialog() {
        // Create a custom dialog box
        return new Promise((resolve) => {
            const dialog = document.createElement('div');
            dialog.className = 'unsaved-changes-dialog';
            dialog.innerHTML = `
                <div class="dialog-overlay"></div>
                <div class="dialog-content">
                    <h3>⚠️ There are unsaved changes</h3>
                    <p>you have ${Object.keys(this.changes).length} The changes have not been saved.</p>
                    <p>Please select：</p>
                    <div class="dialog-actions">
                        <button class="btn btn-primary" id="saveAndReturn">💾 Save and return</button>
                        <button class="btn btn-warning" id="discardAndReturn">🗑️ Discard changes and return</button>
                        <button class="btn btn-secondary" id="cancelReturn">Cancel</button>
                    </div>
                    <p class="dialog-hint">
                        <small>hint：After saving, you can always pass the sessionIDRevert edit</small>
                    </p>
                </div>
            `;
            
            document.body.appendChild(dialog);
            
            // Bind button event
            document.getElementById('saveAndReturn').onclick = () => {
                document.body.removeChild(dialog);
                resolve('save');
            };
            
            document.getElementById('discardAndReturn').onclick = () => {
                document.body.removeChild(dialog);
                resolve('discard');
            };
            
            document.getElementById('cancelReturn').onclick = () => {
                document.body.removeChild(dialog);
                resolve('cancel');
            };
        });
    }

    async confirmAndReturn() {
        // final confirmation dialog
        return new Promise((resolve) => {
            const dialog = document.createElement('div');
            dialog.className = 'confirm-return-dialog';
            dialog.innerHTML = `
                <div class="dialog-overlay"></div>
                <div class="dialog-content">
                    <h3>🔙 Confirm return to home page</h3>
                    <p>Are you sure you want to end the current edit and return to the home page?？</p>
                    <div class="dialog-options">
                        <label>
                            <input type="checkbox" id="deleteTemplate" checked>
                            Delete uploaded template files（recommend）
                        </label>
                        <p class="option-hint"><small>When checked, the template file will be cleared. Need to re-upload to edit</small></p>
                    </div>
                    <div class="dialog-actions">
                        <button class="btn btn-primary" id="confirmReturn">OK to return</button>
                        <button class="btn btn-secondary" id="cancelReturnFinal">Cancel</button>
                    </div>
                </div>
            `;
            
            document.body.appendChild(dialog);
            
            document.getElementById('confirmReturn').onclick = async () => {
                const deleteTemplate = document.getElementById('deleteTemplate').checked;
                
                // show loading status
                const confirmBtn = document.getElementById('confirmReturn');
                const originalText = confirmBtn.innerHTML;
                confirmBtn.innerHTML = '⏳ Cleaning up...';
                confirmBtn.disabled = true;
                
                try {
                    // callAPIClean session and template files
                    const response = await fetch(`/api/cleanup/${this.sessionId}?delete_template=${deleteTemplate}`, {
                        method: 'POST'
                    });
                    
                    const result = await response.json();
                    logger.debug('Clean results:', result);
                    
                    if (result.status === 'success') {
                        this.showStatus('✅ ' + result.message, 'success');
                        
                        // Delay the user to see the success message
                        setTimeout(() => {
                            document.body.removeChild(dialog);
                            // Force refresh to home page（Skip cache）
                            window.location.href = '/?return=true&t=' + Date.now();
                        }, 800);
                    } else {
                        this.showStatus('❌ ' + result.message, 'error');
                        confirmBtn.innerHTML = originalText;
                        confirmBtn.disabled = false;
                    }
                    
                } catch (error) {
                    logger.error('Cleanup failed:', error);
                    this.showStatus('❌ Cleanup failed: ' + error.message, 'error');
                    confirmBtn.innerHTML = originalText;
                    confirmBtn.disabled = false;
                }
                
                resolve(true);
            };
            
            document.getElementById('cancelReturnFinal').onclick = () => {
                document.body.removeChild(dialog);
                resolve(false);
            };
        });
    }
}

// Global functions provideHTMLcall
function saveChanges() {
    window.docxEditor.saveChanges();
}

function resetForm() {
    window.docxEditor.resetForm();
}

function exportToDocx() {
    window.docxEditor.exportToDocx();
}

function exportToPDF() {
    window.docxEditor.exportToPDF();
}

function enableAllEditing() {
    window.docxEditor.enableAllEditing();
}

// Simple confirmation dialog function
function confirmDialog(message, buttons) {
    // Here you can use browser native prompt or custom implementation
    // Simplified version：Use browser native confirm
    if (confirm(message)) {
        return 0; // first button
    }
    return 2; // Cancel
}

// Initialize editor
document.addEventListener('DOMContentLoaded', function() {
    window.docxEditor = new DocxEditor();
    logger.debug('🎯 DOCXPress Editor has been initialized');
});

// Or if you already have this function. Just export to global
if (typeof enableAllEditing === 'function') {
    window.enableAllEditing = enableAllEditing;
}

// Export to global scope
window.returnToHome = function() {
    if (window.docxEditor && window.docxEditor.returnToHome) {
        window.docxEditor.returnToHome();
    } else {
        // Return directly to homepage（Downgrade plan）
        if (confirm('Are you sure you want to return to the home page?？Unsaved changes will be lost.')) {
            window.location.href = '/';
        }
    }
};