from PIL import Image
import numpy as np

def load_and_preprocess(image_path: str):
    """
    Load an image from the specified path and preprocess it for model input.

    Args:
        image_path (str): The path to the image file.
    """
    img=Image.open(image_path).convert("RGB")
    img.thumbnail((500,500))

    array=np.array(img)

    h,w,c=array.shape

    normalized_array = array.astype(np.float32) / 255.0

    reshaped_matrix=np.reshape(normalized_array,(h*w,3))

    return reshaped_matrix,(h,w,c)