/**
 * gym/verification.js
 *
 * Two-step verification flow:
 *   Step 1 – User fills doc name + uploads file and clicks Pay ₹500 & Submit
 *   Step 2 – Frontend calls /api/v1/verification/initiate-payment/ which
 *             creates a draft VerificationRequest + a pending Payment, then
 *             calls /api/v1/payments/<id>/success/ to mark the
 *             payment as paid (simulated gateway). In production replace the
 *             success call with your Razorpay callback.
 */
import { gymApiFetch, getToken } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading    = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content    = document.getElementById('verification-content');
    const form       = document.getElementById('verifyForm');
    const uploadCard = document.getElementById('upload-card');

    const statusTitle = document.getElementById('status-title');
    const statusDesc  = document.getElementById('status-desc');
    const statusIcon  = document.getElementById('status-icon');
    const adminNotes  = document.getElementById('admin-notes-box');

    async function loadStatus() {
        try {
            const res = await gymApiFetch('/api/v1/verification/');
            if (!res) return;
            if (!res.ok) throw new Error('Could not check verification status.');

            const data     = await res.json();
            const requests = Array.isArray(data) ? data : (data.results || []);

            loading.hidden  = true;
            content.hidden  = false;

            if (requests.length === 0) {
                statusIcon.textContent  = '📄';
                statusTitle.textContent = 'Facility Not Verified';
                statusDesc.textContent  = 'Submit your commercial gym registration or business license below to get verified on the platform.';
                uploadCard.hidden       = false;
                return;
            }

            const latest = requests[0];

            if (latest.status === 'APPROVED') {
                statusIcon.textContent  = '✅';
                statusTitle.textContent = 'Verified Facility';
                statusTitle.style.color = '#16a34a';
                statusDesc.textContent  = `Your gym is verified via "${latest.document_name}". The verified badge is visible on the discovery catalog.`;
                uploadCard.hidden       = true;
            } else if (latest.status === 'PENDING') {
                statusIcon.textContent  = '⏳';
                statusTitle.textContent = 'Verification In Review';
                statusTitle.style.color = '#d97706';
                const createdDate = latest.created_at ? new Date(latest.created_at).toLocaleDateString() : '';
                statusDesc.textContent  = `Your document "${latest.document_name}" was submitted on ${createdDate} and is currently being verified by platform administrators.`;
                uploadCard.hidden       = true;
            } else if (latest.status === 'REJECTED') {
                statusIcon.textContent  = '❌';
                statusTitle.textContent = 'Verification Declined';
                statusTitle.style.color = '#dc2626';
                statusDesc.textContent  = 'Your previous verification request was rejected. Please review administrative remarks and submit an updated document.';
                if (latest.admin_notes) {
                    adminNotes.hidden      = false;
                    adminNotes.textContent = `Admin remark: ${latest.admin_notes}`;
                }
                uploadCard.hidden = false;
            }

        } catch (err) {
            loading.hidden = true;
            errorState.hidden = false;
            errorState.textContent = err.message || 'Failed to load verification status.';
        }
    }

    await loadStatus();

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        const docName = document.getElementById('doc-name').value.trim();
        const docFile = document.getElementById('doc-file').files[0];
        if (!docFile) return;

        const btn = document.getElementById('btn-submit-verify');
        btn.disabled = true;
        btn.textContent = 'Uploading document...';

        try {
            // ── Step 1: Upload doc + create draft VerificationRequest + pending Payment ──
            const formData = new FormData();
            formData.append('verification_type', 'GYM');
            formData.append('document_name', docName);
            formData.append('document', docFile);

            const token = getToken();
            const initRes = await fetch('/api/v1/verification/initiate-payment/', {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`,
                },
                body: formData,
            });

            if (!initRes.ok) {
                const errData = await initRes.json().catch(() => ({}));
                throw new Error(
                    errData.detail ||
                    Object.values(errData).flat().join(' ') ||
                    'Failed to initiate payment.'
                );
            }

            const { payment_id } = await initRes.json();

            btn.textContent = 'Processing payment...';

            // ── Step 2: Confirm payment success ──────────────────────────────────────────
            // In production: integrate Razorpay here; call /success/ in the Razorpay callback.
            const successRes = await fetch(`/api/v1/payments/${payment_id}/success/`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({}),
            });

            if (!successRes.ok) {
                const errData = await successRes.json().catch(() => ({}));
                throw new Error(
                    errData.detail ||
                    Object.values(errData).flat().join(' ') ||
                    'Payment could not be confirmed. Please try again or contact support.'
                );
            }

            alert('Payment successful! Your gym verification application has been submitted. Administrators will review your facility credentials.');
            form.reset();
            await loadStatus();

        } catch (err) {
            alert(err.message || 'Could not complete the verification submission.');
        } finally {
            btn.disabled = false;
            btn.textContent = 'Pay ₹500 & Submit Verification';
        }
    });
});
