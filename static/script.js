document.addEventListener('DOMContentLoaded', () => {
    const designOptions = document.querySelectorAll('.design-option');
    const imageUpload = document.getElementById('person-image-upload');
    const tryOnButton = document.getElementById('try-on-button');
    const resultImage = document.getElementById('result-image');
    const loader = document.getElementById('loader');
    const imagePreview = document.getElementById('image-preview');

    let selectedDesignSrc = null;

    /**
     * Event listener for design selection.
     */
    designOptions.forEach(option => {
        option.addEventListener('click', (e) => {
            // Remove 'selected' class from all options
            designOptions.forEach(opt => opt.classList.remove('selected'));
            // Add 'selected' class to the clicked option
            e.target.classList.add('selected');
            selectedDesignSrc = e.target.dataset.designSrc;
            console.log(`Selected design: ${selectedDesignSrc}`);
        });
    });

    /**
     * Event listener for file upload to show a preview.
     */
    if (imagePreview) {
        imageUpload.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = (event) => {
                    imagePreview.src = event.target.result;
                };
                reader.readAsDataURL(file);
            } else {
                // Reset to placeholder if no file is selected
                imagePreview.src = "data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 3 4'%3e%3crect width='100%25' height='100%25' fill='%23e9e9e9'/%3e%3ctext x='50%25' y='50%25' font-family='sans-serif' font-size='0.25' fill='%23888' dominant-baseline='middle' text-anchor='middle'%3eYour Photo%3c/text%3e%3c/svg%3e";
            }
        });
    } else {
        console.warn('Image preview element with ID "image-preview" not found. Preview functionality will be disabled.');
    }

    /**
     * Event listener for the "Try It On" button.
     */
    tryOnButton.addEventListener('click', async () => {
        const personImageFile = imageUpload.files[0];

        // --- Input Validation ---
        if (!personImageFile) {
            alert('Please upload a photo of yourself first.');
            return;
        }
        if (!selectedDesignSrc) {
            alert('Please select a design to try on.');
            return;
        }

        // --- Prepare data for sending ---
        const formData = new FormData();
        formData.append('person_image', personImageFile);
        formData.append('garment_image', selectedDesignSrc);

        // --- Show loader and make API call ---
        showLoader(true);

        try {
            const response = await fetch('/tryon', {
                method: 'POST',
                body: formData,
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || 'An unknown error occurred.');
            }

            const data = await response.json();

            // --- Wait for the new image to load before hiding the loader ---
            const onImageLoad = () => {
                // Hide the loader only after the image is ready
                showLoader(false);
                // Clean up event listeners to prevent memory leaks
                resultImage.removeEventListener('load', onImageLoad);
                resultImage.removeEventListener('error', onImageLoad); // Also hide loader on error
            };

            resultImage.addEventListener('load', onImageLoad);
            resultImage.addEventListener('error', onImageLoad); // Important for handling broken image links

            // Start loading the new image
            resultImage.src = data.result_url + `?t=${new Date().getTime()}`; // Cache-busting

        } catch (error) {
            console.error('Error during try-on:', error);
            alert(`Failed to generate try-on: ${error.message}`);
            showLoader(false); // Hide loader if there was a network error
        }
    });

    /**
     * Shows or hides the loading spinner.
     * @param {boolean} isLoading
     */
    function showLoader(isLoading) {
        if (isLoading) {
            loader.classList.remove('hidden');
            tryOnButton.disabled = true;
        } else {
            loader.classList.add('hidden');
            tryOnButton.disabled = false;
        }
    }
});