"""
ExamSecure Phase 2 - Face Processing Utilities (Windows Compatible)
Handles face detection, validation, encoding, and database storage

This version uses OpenCV's DNN face detector for better Windows compatibility
(does not require dlib/face-recognition compilation)
"""
import cv2
import numpy as np
import pickle
import base64
import hashlib
from io import BytesIO
from PIL import Image
from .db import execute_query, get_db_connection
from mysql.connector import Error
import os

# ============================================
# CONFIGURATION
# ============================================
MIN_FACE_SIZE = 50  # Minimum face dimension in pixels (lowered for webcam)
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB max file size
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp'}
FACE_ENCODING_SIZE = 128  # Size of our custom encoding vector

# Path to OpenCV's Haar Cascade classifier
CASCADE_PATH = cv2.data.haarcascades + 'haarcascade_frontalface_alt2.xml'


# ============================================
# IMAGE VALIDATION FUNCTIONS
# ============================================
def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def validate_image_file(file_data, filename=None):
    """
    Validate image file before processing
    
    Args:
        file_data: Binary file data
        filename: Original filename (optional)
    
    Returns:
        tuple: (success: bool, message: str, image_array: numpy.ndarray or None)
    """
    # Check file size
    if len(file_data) > MAX_IMAGE_SIZE:
        return False, "Image file too large. Maximum size is 10MB.", None
    
    # Check file extension if filename provided
    if filename and not allowed_file(filename):
        return False, f"Invalid file format. Allowed: {', '.join(ALLOWED_EXTENSIONS)}", None
    
    try:
        # Convert binary data to numpy array for OpenCV
        nparr = np.frombuffer(file_data, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            return False, "Could not read image file. Please upload a valid image.", None
        
        # Check image dimensions
        height, width = image.shape[:2]
        if height < MIN_FACE_SIZE or width < MIN_FACE_SIZE:
            return False, f"Image too small. Minimum size is {MIN_FACE_SIZE}x{MIN_FACE_SIZE} pixels.", None
        
        return True, "Image validated successfully.", image
        
    except Exception as e:
        return False, f"Error processing image: {str(e)}", None


def decode_base64_image(base64_string):
    """
    Decode a base64 image string (from webcam capture) to numpy array
    
    Args:
        base64_string: Base64 encoded image data (may include data URI prefix)
    
    Returns:
        tuple: (success: bool, message: str, image_array: numpy.ndarray or None)
    """
    try:
        # Remove data URI prefix if present
        if ',' in base64_string:
            base64_string = base64_string.split(',')[1]
        
        # Decode base64 to binary
        image_data = base64.b64decode(base64_string)
        
        # Convert to numpy array
        nparr = np.frombuffer(image_data, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            return False, "Could not decode webcam image.", None
        
        return True, "Webcam image decoded successfully.", image
        
    except Exception as e:
        return False, f"Error decoding webcam image: {str(e)}", None


# ============================================
# FACE DETECTION (OpenCV Haar Cascade)
# ============================================
def detect_faces(image):
    """
    Detect faces in an image using OpenCV's Haar Cascade classifier
    
    Args:
        image: numpy.ndarray (BGR format from OpenCV)
    
    Returns:
        tuple: (success: bool, message: str, face_locations: list of (x, y, w, h))
    """
    try:
        # Load the cascade classifier
        face_cascade = cv2.CascadeClassifier(CASCADE_PATH)
        
        if face_cascade.empty():
            return False, "Face detection model not found. Please check OpenCV installation.", []
        
        # Convert to grayscale for detection
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Detect faces — use robust settings for alt2 model
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=3,
            minSize=(MIN_FACE_SIZE, MIN_FACE_SIZE),
            flags=cv2.CASCADE_SCALE_IMAGE
        )
        
        num_faces = len(faces)
        
        if num_faces == 0:
            return False, "No face detected in the image.", []
        
        # If multiple faces detected, alert the user rather than guessing
        if num_faces > 1:
            return False, f"Multiple faces detected ({num_faces} persons).", []
        
        # Convert to list of tuples
        face_locations = [(int(x), int(y), int(w), int(h)) for (x, y, w, h) in faces]
        
        return True, "Single face detected successfully.", face_locations
        
    except Exception as e:
        return False, f"Error during face detection: {str(e)}", []


def validate_face_quality(image, face_location):
    """
    Perform additional quality checks on detected face
    
    Args:
        image: numpy.ndarray (BGR format)
        face_location: tuple (x, y, w, h)
    
    Returns:
        tuple: (success: bool, message: str)
    """
    try:
        x, y, w, h = face_location
        
        # Extract face region
        face_region = image[y:y+h, x:x+w]
        
        # Check if face region is too dark or too bright
        gray_face = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY)
        mean_brightness = np.mean(gray_face)
        
        if mean_brightness < 30:
            return False, "Image is too dark. Please ensure adequate lighting."
        
        if mean_brightness > 240:
            return False, "Image is too bright or overexposed. Please reduce lighting."
        
        # Check for blur using Laplacian variance
        laplacian_var = cv2.Laplacian(gray_face, cv2.CV_64F).var()
        
        if laplacian_var < 50:
            return False, "Image appears blurry. Please upload a sharper image."
        
        return True, "Face quality check passed."
        
    except Exception as e:
        return False, f"Error during quality check: {str(e)}"


# ============================================
# FACE ENCODING (OpenCV-based feature extraction)
# ============================================
def generate_face_encoding(image, face_location):
    """
    Generate a face encoding using OpenCV feature extraction
    Creates a normalized feature vector from the face region
    
    Args:
        image: numpy.ndarray (BGR format from OpenCV)
        face_location: tuple (x, y, w, h)
    
    Returns:
        tuple: (success: bool, message: str, encoding: numpy.ndarray or None)
    """
    try:
        x, y, w, h = face_location
        
        # Extract and resize face region to standard size
        face_region = image[y:y+h, x:x+w]
        face_resized = cv2.resize(face_region, (128, 128))
        
        # Convert to grayscale
        gray_face = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)
        
        # Apply histogram equalization for normalization
        equalized = cv2.equalizeHist(gray_face)
        
        # Generate encoding using multiple methods combined:
        # 1. Resize to smaller grid and flatten (basic spatial features)
        small = cv2.resize(equalized, (8, 8)).flatten().astype(np.float32)
        
        # 2. Compute histogram features
        hist = cv2.calcHist([equalized], [0], None, [32], [0, 256]).flatten()
        hist = hist / (hist.sum() + 1e-7)  # Normalize
        
        # 3. Compute LBP-like features using Sobel gradients
        sobelx = cv2.Sobel(equalized, cv2.CV_64F, 1, 0, ksize=3)
        sobely = cv2.Sobel(equalized, cv2.CV_64F, 0, 1, ksize=3)
        
        # Compute gradient magnitude and direction histograms
        magnitude = np.sqrt(sobelx**2 + sobely**2)
        mag_hist = cv2.calcHist([magnitude.astype(np.float32)], [0], None, [32], [0, 256]).flatten()
        mag_hist = mag_hist / (mag_hist.sum() + 1e-7)
        
        # Combine all features into encoding vector
        encoding = np.concatenate([
            small / 255.0,  # 64 features (normalized pixel values)
            hist,           # 32 features (intensity histogram)
            mag_hist        # 32 features (gradient histogram)
        ])  # Total: 128 features
        
        # Ensure it's the right size
        if len(encoding) != FACE_ENCODING_SIZE:
            encoding = np.resize(encoding, FACE_ENCODING_SIZE)
        
        # Normalize the encoding
        norm = np.linalg.norm(encoding)
        if norm > 0:
            encoding = encoding / norm
        
        return True, "Face encoding generated successfully.", encoding.astype(np.float32)
        
    except Exception as e:
        return False, f"Error generating face encoding: {str(e)}", None


def serialize_encoding(encoding):
    """
    Serialize face encoding for database storage
    
    Args:
        encoding: numpy.ndarray (128-dimensional face encoding)
    
    Returns:
        bytes: Pickled encoding data
    """
    return pickle.dumps(encoding)


def deserialize_encoding(data):
    """
    Deserialize face encoding from database
    
    Args:
        data: bytes (pickled encoding data)
    
    Returns:
        numpy.ndarray: 128-dimensional face encoding
    """
    return pickle.loads(data)


# ============================================
# DATABASE OPERATIONS
# ============================================
def save_face_encoding(student_id, encoding):
    """
    Save or update face encoding in database
    
    Args:
        student_id: int - Student ID to save encoding for
        encoding: numpy.ndarray - 128-dimensional face encoding
    
    Returns:
        tuple: (success: bool, message: str)
    """
    try:
        serialized = serialize_encoding(encoding)
        
        # Check if encoding already exists
        existing = execute_query(
            "SELECT encoding_id FROM face_encodings WHERE student_id = %s",
            (student_id,),
            fetch=True
        )
        
        if existing:
            # Update existing encoding
            execute_query(
                "UPDATE face_encodings SET biometric_data = %s, updated_at = CURRENT_TIMESTAMP WHERE student_id = %s",
                (serialized, student_id),
                fetch=False
            )
            return True, "Face encoding updated successfully."
        else:
            # Insert new encoding
            execute_query(
                "INSERT INTO face_encodings (student_id, biometric_data) VALUES (%s, %s)",
                (student_id, serialized),
                fetch=False
            )
            return True, "Face encoding saved successfully."
            
    except Exception as e:
        return False, f"Database error: {str(e)}"


def get_face_encoding(student_id):
    """
    Retrieve face encoding for a student
    
    Args:
        student_id: int - Student ID
    
    Returns:
        tuple: (exists: bool, encoding: numpy.ndarray or None)
    """
    result = execute_query(
        "SELECT biometric_data FROM face_encodings WHERE student_id = %s",
        (student_id,),
        fetch=True
    )
    
    if result and result[0]['biometric_data']:
        return True, deserialize_encoding(result[0]['biometric_data'])
    
    return False, None


def has_face_encoding(student_id):
    """
    Check if a student has a registered face encoding
    
    Args:
        student_id: int - Student ID
    
    Returns:
        bool: True if encoding exists, False otherwise
    """
    result = execute_query(
        "SELECT encoding_id FROM face_encodings WHERE student_id = %s",
        (student_id,),
        fetch=True
    )
    return bool(result)


def delete_face_encoding(student_id):
    """
    Delete face encoding for a student
    
    Args:
        student_id: int - Student ID
    
    Returns:
        tuple: (success: bool, message: str)
    """
    try:
        execute_query(
            "DELETE FROM face_encodings WHERE student_id = %s",
            (student_id,),
            fetch=False
        )
        return True, "Face encoding deleted successfully."
    except Exception as e:
        return False, f"Error deleting encoding: {str(e)}"


def get_face_encoding_info(student_id):
    """
    Get face encoding metadata for a student
    
    Args:
        student_id: int - Student ID
    
    Returns:
        dict or None: Encoding info with created_at and updated_at, or None if not exists
    """
    result = execute_query(
        "SELECT encoding_id, created_at, updated_at FROM face_encodings WHERE student_id = %s",
        (student_id,),
        fetch=True
    )
    
    if result:
        return result[0]
    return None


# ============================================
# MAIN PROCESSING FUNCTION
# ============================================
def process_face_image(image_data, student_id, is_base64=False, filename=None):
    """
    Complete face registration process: validate, detect, encode, and save
    
    Args:
        image_data: Binary image data or base64 string
        student_id: int - Student ID to register face for
        is_base64: bool - True if image_data is base64 encoded
        filename: str - Original filename (for file uploads)
    
    Returns:
        tuple: (success: bool, message: str)
    """
    # Decode/validate image
    if is_base64:
        success, message, image = decode_base64_image(image_data)
    else:
        success, message, image = validate_image_file(image_data, filename)
    
    if not success:
        return False, message
    
    # Detect faces
    success, message, face_locations = detect_faces(image)
    if not success:
        return False, message
    
    # Quality check
    success, message = validate_face_quality(image, face_locations[0])
    if not success:
        return False, message
    
    # Generate encoding
    success, message, encoding = generate_face_encoding(image, face_locations[0])
    if not success:
        return False, message
    
    # Save to database
    success, message = save_face_encoding(student_id, encoding)
    if not success:
        return False, message
    
    return True, "Face registered successfully! The student's facial data has been securely stored."


# ============================================
# FACE MATCHING (Phase 3)
# ============================================
def get_all_face_encodings():
    """
    Retrieve all face encodings from database for matching
    
    Returns:
        dict: {student_id: encoding_array}
    """
    try:
        results = execute_query(
            "SELECT student_id, biometric_data FROM face_encodings",
            fetch=True
        )
        
        encodings = {}
        for row in results:
            if row['biometric_data']:
                encodings[row['student_id']] = deserialize_encoding(row['biometric_data'])
                
        return encodings
    except Exception as e:
        print(f"Error loading encodings: {e}")
        return {}


def find_best_match(unknown_encoding, known_encodings, tolerance=0.6):
    """
    Find the best match for a face encoding against a dictionary of known encodings
    
    Args:
        unknown_encoding: numpy.ndarray - The encoding to identify
        known_encodings: dict - {student_id: encoding_array}
        tolerance: float - Distance threshold (lower is stricter)
        
    Returns:
        tuple: (student_id or None, confidence_score)
    """
    if not known_encodings:
        return None, 0.0
        
    best_match_id = None
    best_distance = float('inf')
    
    # Compare against all known encodings
    for student_id, known_encoding in known_encodings.items():
        # Calculate Euclidean distance
        distance = np.linalg.norm(known_encoding - unknown_encoding)
        
        if distance < best_distance:
            best_distance = distance
            best_match_id = student_id
            
    # Check if best match is within tolerance
    if best_distance <= tolerance:
        # Convert distance to confidence score (0 to 1)
        # 0 distance = 1.0 confidence, tolerance distance = ~0.5 confidence
        confidence = max(0.0, 1.0 - best_distance)
        return best_match_id, float(confidence)
        
    return None, 0.0
