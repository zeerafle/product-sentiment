import kagglehub

handle = 'zeerafle/tokopedia-product-reviews'
local_dataset_dir = 'data/'

# Create a new dataset
kagglehub.dataset_upload(handle, local_dataset_dir)
