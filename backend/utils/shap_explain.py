# backend/utils/shap_explain.py
# Placeholder for SHAP explainability usage with a pipeline model.
# Using SHAP properly requires careful extraction of preprocessor feature names.

import joblib
import shap
import pandas as pd

def explain_instance(model_path, instance_df, nsamples=50):
    model = joblib.load(model_path)
    # If model is a tree-based pipeline, attempt to use TreeExplainer on inner estimator
    try:
        tree = model.named_steps.get('model') or model.named_steps.get('rf')
        explainer = shap.TreeExplainer(tree)
        shap_values = explainer.shap_values(instance_df)
        return shap_values
    except Exception:
        # fallback: KernelExplainer (slow)
        explainer = shap.KernelExplainer(model.predict, shap.sample(instance_df, nsamples))
        vals = explainer.shap_values(instance_df)
        return vals
