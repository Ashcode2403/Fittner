import { trainerApiFetch } from '/static/js/api.js';

function setStep(step) {
    for (let i = 1; i <= 4; i++) {
        const card = document.getElementById(`step-${i}`);
        const ind = document.getElementById(`step-ind-${i}`);
        const circle = ind.querySelector('.circle');
        const text = ind.querySelector('span');

        if (i === step) {
            card.hidden = false;
            circle.style.background = 'var(--gray-900)';
            circle.style.color = '#fff';
            text.style.fontWeight = '600';
            text.style.color = 'var(--gray-900)';
        } else if (i < step) {
            card.hidden = true;
            circle.style.background = '#16a34a';
            circle.style.color = '#fff';
            circle.textContent = '✔';
            text.style.fontWeight = '400';
            text.style.color = 'var(--gray-600)';
        } else {
            card.hidden = true;
            circle.style.background = 'var(--gray-200)';
            circle.style.color = 'var(--gray-700)';
            circle.textContent = i;
            text.style.fontWeight = '400';
            text.style.color = 'var(--gray-500)';
        }
    }
}

document.addEventListener('DOMContentLoaded', () => {
    trainerApiFetch('/api/v1/trainers/profile/')
        .then(async (response) => {
            if (!response?.ok) return;
            const profile = await response.json();
            document.getElementById('setup-bio').value = profile.bio || '';
            document.getElementById('setup-location').value = profile.location || '';
            document.getElementById('setup-fee').value = profile.consultation_fee || '';
            document.getElementById('setup-exp-years').value = profile.years_of_experience || '';
        })
        .catch((error) => console.error('Unable to load trainer profile:', error));

    // Step 1 -> 2
    document.getElementById('btn-next-1').addEventListener('click', async () => {
        const bio = document.getElementById('setup-bio').value.trim();
        const location = document.getElementById('setup-location').value.trim();
        const errorMessage = document.getElementById('profile-setup-error');
        if (!bio || !location) {
            errorMessage.textContent = 'Add your bio and location to continue.';
            errorMessage.hidden = false;
            return;
        }
        const consultation_fee = document.getElementById('setup-fee').value || "0.00";
        const years_of_experience = parseInt(document.getElementById('setup-exp-years').value) || 0;

        const response = await trainerApiFetch('/api/v1/trainers/profile/', {
            method: 'PATCH',
            body: JSON.stringify({ bio, location, consultation_fee, years_of_experience })
        });
        if (!response?.ok) {
            errorMessage.textContent = 'Could not save your profile. Please try again.';
            errorMessage.hidden = false;
            return;
        }
        errorMessage.hidden = true;
        setStep(2);
    });

    // Step 2 navigation
    document.getElementById('btn-back-2').addEventListener('click', () => setStep(1));
    document.getElementById('btn-next-2').addEventListener('click', async () => {
        const institution = document.getElementById('edu-inst').value.trim();
        const qualification = document.getElementById('edu-qual').value.trim();
        const start_year = parseInt(document.getElementById('edu-start').value) || null;
        const end_year = parseInt(document.getElementById('edu-end').value) || null;

        if (institution && qualification) {
            await trainerApiFetch('/api/v1/trainers/education/', {
                method: 'POST',
                body: JSON.stringify({ institution, qualification, start_year, end_year })
            });
        }
        setStep(3);
    });

    // Step 3 navigation
    document.getElementById('btn-back-3').addEventListener('click', () => setStep(2));
    document.getElementById('btn-next-3').addEventListener('click', async () => {
        const organization = document.getElementById('exp-org').value.trim();
        const position = document.getElementById('exp-pos').value.trim();
        const start_date = document.getElementById('exp-start').value || null;
        const end_date = document.getElementById('exp-end').value || null;

        if (organization && position && start_date) {
            await trainerApiFetch('/api/v1/trainers/experience/', {
                method: 'POST',
                body: JSON.stringify({ organization, position, start_date, end_date, is_current: !end_date })
            });
        }
        setStep(4);
    });

    // Step 4 navigation & finish
    document.getElementById('btn-back-4').addEventListener('click', () => setStep(3));
    document.getElementById('btn-finish').addEventListener('click', async () => {
        const name = document.getElementById('spec-name').value.trim();
        const description = document.getElementById('spec-desc').value.trim();

        if (name) {
            await trainerApiFetch('/api/v1/trainers/specializations/', {
                method: 'POST',
                body: JSON.stringify({ name, description })
            });
        }
        window.location.href = '/trainer/dashboard/';
    });
});
