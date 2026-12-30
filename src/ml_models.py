"""Estimators shared by training, test and serving."""
from sklearn.base import BaseEstimator, RegressorMixin
import numpy as np

class Persistence(RegressorMixin, BaseEstimator):
    """Seven days ahead = last observed %; no model learning."""
    def fit(self, X, y=None):
        self.is_fitted_ = True
        return self

    def predict(self, X):
        return np.asarray(X["current"], dtype=float)
