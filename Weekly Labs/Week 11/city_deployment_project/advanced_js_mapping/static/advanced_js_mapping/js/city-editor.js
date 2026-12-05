'use strict';
(function () {
    const form = document.getElementById('cityEditorForm');
    if (!form) return;

    const citySelect = document.getElementById('editorCity');
    const nameInput = document.getElementById('editorName');
    const countryInput = document.getElementById('editorCountry');
    const populationInput = document.getElementById('editorPopulation');
    const latInput = document.getElementById('editorLat');
    const lngInput = document.getElementById('editorLng');
    const statusDiv = document.getElementById('editorStatus');

    function getCsrfToken() {
        const el = document.querySelector('[name=csrfmiddlewaretoken]');
        return el ? el.value : '';
    }

    function showStatus(message, isError) {
        statusDiv.textContent = message;
        statusDiv.className = 'mt-2 alert ' + (isError ? 'alert-danger' : 'alert-success');
        statusDiv.hidden = false;
    }

    citySelect.addEventListener('change', function () {
        const selectedOption = this.options[this.selectedIndex];
        if (!this.value) {
            nameInput.value = '';
            countryInput.value = '';
            populationInput.value = '';
            latInput.required = true;
            lngInput.required = true;
            return;
        }
        latInput.required = false;
        lngInput.required = false;
        const text = selectedOption.text;
        const parts = text.split(', ');
        nameInput.value = parts[0] || '';
        countryInput.value = parts.slice(1).join(', ') || '';
    });

    form.addEventListener('submit', function (e) {
        e.preventDefault();
        const cityId = citySelect.value;
        const isNew = !cityId;

        const payload = {
            name: nameInput.value.trim(),
            country: countryInput.value.trim(),
            population: parseInt(populationInput.value, 10),
        };

        let url, method;
        if (isNew) {
            payload.latitude = parseFloat(latInput.value);
            payload.longitude = parseFloat(lngInput.value);
            url = '/advanced-js-mapping/api/cities/create/';
            method = 'POST';
        } else {
            url = '/advanced-js-mapping/api/cities/' + cityId + '/';
            method = 'PUT';
        }

        fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken(),
            },
            body: JSON.stringify(payload),
        })
            .then(function (response) {
                return response.json().then(function (data) {
                    return { ok: response.ok, data: data };
                });
            })
            .then(function (result) {
                if (result.ok) {
                    showStatus('Saved: ' + result.data.name, false);
                    setTimeout(function () { location.reload(); }, 1200);
                } else {
                    const msg = typeof result.data.error === 'object'
                        ? JSON.stringify(result.data.error)
                        : result.data.error || 'Error saving city.';
                    showStatus(msg, true);
                }
            })
            .catch(function (err) {
                showStatus('Network error: ' + err.message, true);
            });
    });
})();
