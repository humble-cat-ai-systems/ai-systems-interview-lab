# 05 · Canonical ML Fundamentals (20 Questions)

- [ ] **31. Why doesn't MSE work well as the loss function for Logistic Regression?**
  *Interviewer signal:* Composing MSE with sigmoid makes the loss non-convex with flat, vanishing-gradient regions when confident predictions are wrong; binary cross-entropy (MLE) is convex in `w` and scales gradient proportionally to error `(\hat{y} - y)`.
- [ ] **32. Explain the Bias-Variance tradeoff — how do bagging and boosting shift each term?**
  *Interviewer signal:* Bagging (Random Forest) averages high-variance, low-bias deep trees to cut variance (`\propto \rho \sigma^2 + \frac{1-\rho}{B}\sigma^2`); boosting (GBDT) sequentially fits residuals of shallow weak learners to drive down bias.
- [ ] **33. Why does L1 (Lasso) regularization produce exact zero weights while L2 (Ridge) only shrinks them?**
  *Interviewer signal:* Geometrically, the L1 diamond corners lie on coordinate axes where level-set contours intersect first; gradient-wise, L1 adds a constant `\pm \lambda` push toward zero regardless of weight magnitude, whereas L2's `2\lambda w` vanishes near zero.
- [ ] **34. Random Forest vs. GBDT (XGBoost / LightGBM) — when does each win or overfit?**
  *Interviewer signal:* GBDT usually wins on tabular accuracy when tuned, but overfits noisy labels or small datasets faster; Random Forest trains embarrassingly in parallel, is less sensitive to hyperparameters, and resists label noise better.
- [ ] **35. How do you choose `max_features` in Random Forest, and why does feature subsampling help?**
  *Interviewer signal:* Defaults like `\sqrt{p}` (classification) or `p/3` (regression) decorrelate trees so dominant predictors don't force every tree to split identically, reducing inter-tree correlation `\rho` and ensemble variance.
- [ ] **36. ROC-AUC vs. PR-AUC — when does a `0.98` ROC-AUC model still fail badly in production?**
  *Interviewer signal:* Under severe class imbalance (e.g., 0.1% fraud), huge true-negative counts keep `FPR = FP / (FP + TN)` tiny even with thousands of false positives; PR-AUC focuses directly on Precision vs. Recall of the positive class.
- [ ] **37. How do you handle `1:1000` class imbalance without destroying probability calibration?**
  *Interviewer signal:* Downsampling or `class_weight` shifts predicted log-odds; if calibrated probabilities are needed for expected-value decisions, recalibrate post-hoc (Platt scaling / isotonic) or apply the analytical log-odds prior offset.
- [ ] **38. What causes subtle data leakage in cross-validation and time-series splits?**
  *Interviewer signal:* Fitting scalers, imputers, PCA, or target encoders on the full dataset before splitting leaks test distribution stats; random k-fold on temporal data leaks future targets—always wrap transforms inside fold-local pipelines and use time-ordered splits.
- [ ] **39. BatchNorm vs. LayerNorm vs. RMSNorm — why did LLMs drop BatchNorm and then adopt RMSNorm?**
  *Interviewer signal:* BatchNorm depends on batch statistics (breaks with variable sequence lengths, small batches, and autoregressive decoding); LayerNorm normalizes across the hidden dim per token, and RMSNorm drops mean-centering (`\mu`) for faster fused kernels with equivalent stability.
- [ ] **40. Why does AdamW outperform L2-regularized Adam (`Adam + L2`)?**
  *Interviewer signal:* Adding L2 to the loss couples weight decay with `1 / \sqrt{v_t}`, shrinking effective regularization on weights with large historical gradients; AdamW decouples weight decay directly from the adaptive gradient step.
- [ ] **41. Pros and cons of Sigmoid vs. ReLU / GELU / SwiGLU in deep networks?**
  *Interviewer signal:* Sigmoid saturates at both tails (vanishing gradients, non-zero-centered outputs) so it's mainly reserved for binary output gates; ReLU/GELU/SwiGLU avoid positive-side saturation and train far deeper networks reliably.
- [ ] **42. How do you compute Softmax + Cross-Entropy without `NaN` or floating-point overflow?**
  *Interviewer signal:* Use the log-sum-exp trick—subtract `m = max(logits)` before `exp(logits - m)`—and fuse `log_softmax` with NLL rather than computing `log(softmax(x))` separately.
- [ ] **43. How does Dropout behave differently between training and inference?**
  *Interviewer signal:* Training randomly zeroes activations with probability `p` and scales survivors by `1 / (1 - p)` (inverted dropout) so inference runs deterministically with all weights active and no extra scaling step.
- [ ] **44. Explain KL Divergence vs. Cross-Entropy — why does `KL(P || Q)` vs. `KL(Q || P)` matter?**
  *Interviewer signal:* `H(P, Q) = H(P) + KL(P || Q)`; forward `KL(P || Q)` is mode-covering (penalizes `Q` heavily wherever `P > 0`, as in MLE/SFT), while reverse `KL(Q || P)` is mode-seeking (locks onto high-probability modes of `P`, as in distillation/RL regularization).
- [ ] **45. How do you evaluate K-Means clustering and choose `K` without ground-truth labels?**
  *Interviewer signal:* Combine Elbow/inertia curves, Silhouette score, and cluster stability across seeds with downstream task utility; note that K-Means assumes spherical, equal-variance clusters and requires feature scaling.
- [ ] **46. PCA vs. t-SNE / UMAP — which preserves global variance, and why can't t-SNE transform new production rows directly?**
  *Interviewer signal:* PCA is a linear orthogonal projection preserving global variance with an explicit `W` matrix for unseen inputs; t-SNE optimizes a non-parametric pairwise KL objective for local 2D/3D neighborhoods with no out-of-sample transform.
- [ ] **47. When does feature scaling (`StandardScaler` vs. `MinMax` vs. `RobustScaler`) matter, and which models are invariant?**
  *Interviewer signal:* Distance-based (k-NN, K-Means, RBF SVM), gradient-based (linear/logistic, neural nets), and regularized models require scaling (`RobustScaler` resists outliers); decision trees and ensembles are invariant to monotonic feature scaling.
- [ ] **48. How do you tune a classification threshold under asymmetric business costs (`FP` vs. `FN`)?**
  *Interviewer signal:* Don't default to `0.5` or raw F1; calibrate probabilities first, then pick threshold `t^*` that minimizes expected cost `c_{FP} \cdot P(y=0|x) + c_{FN} \cdot P(y=1|x)` (i.e., `t^* = c_{FP} / (c_{FP} + c_{FN})`).
- [ ] **49. How do you distinguish underfitting, overfitting, and train/serve skew from metrics?**
  *Interviewer signal:* High train + high val error = underfitting; low train + high val error = overfitting; great offline val + poor online production metrics = train/serve feature skew, leakage, or distribution shift.
- [ ] **50. Why do tree ensembles struggle with extrapolation outside the training range compared to linear or neural models?**
  *Interviewer signal:* Decision trees partition space into axis-aligned step functions bounded by training leaf means, so predictions flatten at the min/max seen target values when input features trend beyond the training domain.

---

*Extended notes: [Machine Learning Fundamentals Bank](https://www.educatum.com/interview-questions/machine-learning/).*
