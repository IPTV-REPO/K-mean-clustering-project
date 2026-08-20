import numpy as np
from PIL import Image


def reconstruct_image(model,original_shape):
    "  Reconstruct an image from the KMeans model's cluster centers and labels."
    
    centroids=model.cluster_centers_
    labels=model.labels_

    reconstructed_matrix=centroids[labels]
    scaled_matrix=(reconstructed_matrix*255).astype(np.uint8)

    reconstructed_image=np.reshape(scaled_matrix,original_shape)
    img=Image.fromarray(reconstructed_image)

    return img
   