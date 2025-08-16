"""ML dtypes compatibility layer to handle version conflicts"""
import sys
import ml_dtypes as _ml_dtypes

class MLDtypesCompat:
    """Compatibility wrapper for ml_dtypes to handle missing attributes"""
    
    def __init__(self):
        self._original = _ml_dtypes
        
    def __getattr__(self, name):
        # Try to get from original module first
        try:
            return getattr(self._original, name)
        except AttributeError:
            # Handle missing float8 types in older versions
            if name == 'float8_e3m4':
                # Return a dummy type that won't break imports
                import numpy as np
                return type('float8_e3m4', (np.generic,), {})
            elif name == 'float8_e4m3':
                import numpy as np
                return type('float8_e4m3', (np.generic,), {})
            elif name == 'float8_e4m3b11fnuz':
                import numpy as np
                return type('float8_e4m3b11fnuz', (np.generic,), {})
            elif name == 'float8_e4m3fn':
                import numpy as np
                return type('float8_e4m3fn', (np.generic,), {})
            elif name == 'float8_e4m3fnuz':
                import numpy as np
                return type('float8_e4m3fnuz', (np.generic,), {})
            elif name == 'float8_e5m2fnuz':
                import numpy as np
                return type('float8_e5m2fnuz', (np.generic,), {})
            else:
                # For any other attribute, raise the original error
                raise AttributeError(f"module 'ml_dtypes' has no attribute '{name}'")
    
    def __dir__(self):
        # Include both original attributes and our compatibility ones
        original_attrs = dir(self._original)
        compat_attrs = ['float8_e3m4', 'float8_e4m3', 'float8_e4m3b11fnuz', 
                       'float8_e4m3fn', 'float8_e4m3fnuz', 'float8_e5m2fnuz']
        return list(set(original_attrs + compat_attrs))

# Patch ml_dtypes module system-wide
def patch_ml_dtypes():
    """Apply the compatibility patch to ml_dtypes"""
    compat = MLDtypesCompat()
    
    # Copy all existing attributes
    for attr in dir(_ml_dtypes):
        if not attr.startswith('_'):
            setattr(compat, attr, getattr(_ml_dtypes, attr))
    
    # Replace the module in sys.modules
    sys.modules['ml_dtypes'] = compat
    
    print("ml_dtypes compatibility patch applied successfully")

# Auto-apply patch when this module is imported
patch_ml_dtypes()