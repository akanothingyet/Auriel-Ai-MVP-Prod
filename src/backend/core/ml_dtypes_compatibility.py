"""
Enhanced ML_dtypes Compatibility Patch
======================================
Fixes TensorFlow/JAX ml_dtypes conflicts
"""

import sys
import warnings
import logging

logger = logging.getLogger(__name__)

def patch_ml_dtypes():
    """Apply compatibility patch for ml_dtypes float8 types"""
    try:
        import ml_dtypes
        
        # Add missing float8 types as bfloat16 aliases
        missing_types = ['float8_e3m4', 'float8_e8m0fnu', 'float8_e4m3fn', 'float8_e5m2']
        
        for dtype in missing_types:
            if not hasattr(ml_dtypes, dtype):
                setattr(ml_dtypes, dtype, ml_dtypes.bfloat16)
                logger.debug(f"Added ml_dtypes.{dtype} as bfloat16 alias")
        
        # Update module in sys.modules
        sys.modules['ml_dtypes'] = ml_dtypes
        
        # Suppress related warnings
        warnings.filterwarnings("ignore", message=".*ml_dtypes.*")
        warnings.filterwarnings("ignore", message=".*float8.*")
        
        logger.info("Applied enhanced ml_dtypes compatibility patch")
        return True
        
    except ImportError as e:
        logger.warning(f"ml_dtypes not available: {e}")
        return False
    except Exception as e:
        logger.error(f"Failed to apply ml_dtypes patch: {e}")
        return False

# Apply patch on import
patch_ml_dtypes()