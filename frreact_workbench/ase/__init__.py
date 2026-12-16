"""3D multiscale feature extraction and segmented prediction for FRReact.

The package deliberately separates:
  * GPU feature extraction (optional CuPy backend);
  * CPU Random Forest classification (scikit-learn);
  * spatial validation splits and feature sampling;
  * active-learning query generation;
  * chunked prediction and model persistence.

No class in this package assigns a mineral name or a physical property from
grayscale.  Labels remain algorithmic candidates until independent evidence is
registered.
"""
from .features import FeatureConfig, FEATURE_DEFAULT_SIGMAS_M, extract_features
from .sampling import sample_features, spatial_split
from .rf import RFModel, train_random_forest
from .gpu import cupy_status

__all__ = [
    "FeatureConfig", "FEATURE_DEFAULT_SIGMAS_M", "extract_features",
    "sample_features", "spatial_split",
    "RFModel", "train_random_forest", "cupy_status",
]
