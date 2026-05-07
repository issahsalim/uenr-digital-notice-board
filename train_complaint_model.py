"""
╔══════════════════════════════════════════════════════════════════╗
║       Student Complaint Classifier — Full ML Pipeline            ║
║       LinearSVC + TF-IDF | EDA + Evaluation + Visuals         ║
╚══════════════════════════════════════════════════════════════════╝
Outputs:
  complaint_vectorizer.joblib   ← TF-IDF vectorizer (the dictionary)
  complaint_model.joblib        ← Trained LinearSVC (the brain)
  report/                       ← All generated charts & report
"""

import os, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
from wordcloud import WordCloud

from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (
    classification_report, confusion_matrix, accuracy_score
)
from sklearn.pipeline import Pipeline
import joblib

warnings.filterwarnings("ignore")

# ── Aesthetic config ─────────────────────────────────────────────────────────
PALETTE = {
    "ACADEMIC":      "#4361EE",
    "CAMPUS_LIFE":   "#3ECFB2",
    "FINANCIAL":     "#F77F00",
    "HEALTH":        "#E63946",
    "INTERNATIONAL": "#9B5DE5",
    "OPPORTUNITIES": "#F4B942",
    "OTHER":         "#6C757D",
}
BG      = "#0F172A"   # dark navy background
FG      = "#F1F5F9"   # light text
GRID    = "#1E293B"   # subtle gridlines

plt.rcParams.update({
    "figure.facecolor":  BG,
    "axes.facecolor":    BG,
    "axes.edgecolor":    GRID,
    "axes.labelcolor":   FG,
    "axes.titlecolor":   FG,
    "xtick.color":       FG,
    "ytick.color":       FG,
    "text.color":        FG,
    "grid.color":        GRID,
    "grid.linewidth":    0.5,
    "font.family":       "monospace",
    "savefig.facecolor": BG,
})

REPORT_DIR = "report"
os.makedirs(REPORT_DIR, exist_ok=True)

def save(fig, name):
    path = os.path.join(REPORT_DIR, name)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"   ✓ Saved → {path}")


# ════════════════════════════════════════════════════════════════════════
# STEP 1 ── LOAD DATA
# ════════════════════════════════════════════════════════════════════════
print("\n" + "═"*60)
print("  STEP 1 │ Loading Data")
print("═"*60)

df_raw = pd.read_csv("cleaned_complaints.csv")
print(f"  Raw shape    : {df_raw.shape[0]:,} rows × {df_raw.shape[1]} columns")
print(f"  Columns      : {list(df_raw.columns)}")
df = df_raw.drop_duplicates(subset=["message"]).reset_index(drop=True)
print(f"  After dedup  : {len(df):,} rows  ({df_raw.shape[0]-len(df):,} duplicates removed)")
print(f"  Missing values:\n{df.isnull().sum().to_string()}")


# ════════════════════════════════════════════════════════════════════════
# STEP 2 ── EXPLORATORY DATA ANALYSIS (EDA)
# ════════════════════════════════════════════════════════════════════════
print("\n" + "═"*60)
print("  STEP 2 │ Exploratory Data Analysis")
print("═"*60)

cats   = sorted(df["category"].unique())
colors = [PALETTE.get(c, "#888") for c in cats]

# ── 2-A  Class Distribution ──────────────────────────────────────────
counts = df["category"].value_counts().reindex(cats)
fig, ax = plt.subplots(figsize=(10, 5))
bars = ax.barh(counts.index, counts.values,
               color=[PALETTE.get(c, "#888") for c in counts.index],
               edgecolor="none", height=0.6)
for bar, val in zip(bars, counts.values):
    ax.text(val + 8, bar.get_y() + bar.get_height()/2,
            f"{val:,}", va="center", fontsize=9, color=FG)
ax.set_title("Class Distribution (after oversampling)", fontsize=13, pad=14, fontweight="bold")
ax.set_xlabel("Number of Samples")
ax.invert_yaxis()
ax.grid(axis="x", alpha=0.3)
ax.set_axisbelow(True)
fig.tight_layout()
save(fig, "01_class_distribution.png")
print("  2-A  Class distribution chart generated.")

# ── 2-B  Message Length Distribution ────────────────────────────────
df["msg_length"] = df["message"].str.len()
df["word_count"]  = df["message"].str.split().str.len()

fig, axes = plt.subplots(1, 2, figsize=(13, 5))
for ax, col, label in zip(axes,
                           ["msg_length", "word_count"],
                           ["Character Count", "Word Count"]):
    for cat in cats:
        subset = df[df["category"] == cat][col]
        ax.hist(subset, bins=30, alpha=0.55,
                label=cat, color=PALETTE.get(cat, "#888"), edgecolor="none")
    ax.set_title(f"Message {label} by Category", fontsize=11, fontweight="bold")
    ax.set_xlabel(label)
    ax.set_ylabel("Frequency")
    ax.legend(fontsize=7, framealpha=0.2)
    ax.grid(True, alpha=0.2)

fig.tight_layout()
save(fig, "02_message_length_distribution.png")
print("  2-B  Message length distribution chart generated.")

# ── 2-C  Average Word Count per Category (bar) ──────────────────────
avg_words = df.groupby("category")["word_count"].mean().reindex(cats)
fig, ax = plt.subplots(figsize=(10, 4))
bars = ax.bar(avg_words.index, avg_words.values,
              color=[PALETTE.get(c, "#888") for c in avg_words.index],
              edgecolor="none", width=0.55)
for bar, val in zip(bars, avg_words.values):
    ax.text(bar.get_x() + bar.get_width()/2, val + 0.5,
            f"{val:.1f}", ha="center", fontsize=9, color=FG)
ax.set_title("Average Word Count per Category", fontsize=12, fontweight="bold", pad=12)
ax.set_ylabel("Avg Word Count")
ax.grid(axis="y", alpha=0.3)
ax.set_axisbelow(True)
fig.tight_layout()
save(fig, "03_avg_word_count_per_category.png")
print("  2-C  Average word count chart generated.")

# ── 2-D  Word Clouds per Category ────────────────────────────────────
n = len(cats)
ncols = 3
nrows = (n + ncols - 1) // ncols
fig, axes = plt.subplots(nrows, ncols, figsize=(15, nrows * 4))
axes = axes.flatten()

for i, cat in enumerate(cats):
    text = " ".join(df[df["category"] == cat]["message"].tolist())
    wc = WordCloud(
        width=500, height=300,
        background_color="#0F172A",
        colormap="Blues" if i % 2 == 0 else "Purples",
        max_words=80,
        prefer_horizontal=0.85,
    ).generate(text)
    axes[i].imshow(wc, interpolation="bilinear")
    axes[i].set_title(cat, fontsize=11, fontweight="bold",
                      color=PALETTE.get(cat, FG), pad=8)
    axes[i].axis("off")

for j in range(i + 1, len(axes)):
    axes[j].axis("off")

fig.suptitle("Word Clouds by Category", fontsize=14, fontweight="bold", y=1.01)
fig.tight_layout()
save(fig, "04_word_clouds.png")
print("  2-D  Word cloud grid generated.")


# ════════════════════════════════════════════════════════════════════════
# STEP 3 ── DATA PREPARATION
# ════════════════════════════════════════════════════════════════════════
print("\n" + "═"*60)
print("  STEP 3 │ Data Preparation")
print("═"*60)

X = df["message"]
y = df["category"]

# Encode labels to integers for display purposes
label_list = sorted(y.unique())

X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    random_state=42,
    stratify=y           # ← ensures each split has proportional class representation
)

print(f"  Train set : {len(X_train):,} samples")
print(f"  Test  set : {len(X_test):,} samples")
print(f"  Stratified: Yes (equal class proportion in both sets)")


# ════════════════════════════════════════════════════════════════════════
# STEP 4 ── BUILD PIPELINE & TRAIN
# ════════════════════════════════════════════════════════════════════════
print("\n" + "═"*60)
print("  STEP 4 │ Building Pipeline & Training")
print("═"*60)

# LinearSVC generalises much better than RandomForest for short NLP text.
# CalibratedClassifierCV wraps it to provide predict_proba() support.
pipeline = Pipeline([
    ("tfidf", TfidfVectorizer(
        max_features=15_000,   # wider vocabulary for short sentences
        ngram_range=(1, 2),    # unigrams + bigrams
        sublinear_tf=True,     # log-scale TF → reduces dominance of common words
        min_df=1,              # keep all terms (small dataset)
        strip_accents="unicode",
        analyzer="word",
    )),
    ("clf", CalibratedClassifierCV(
        LinearSVC(
            C=1.0,
            class_weight="balanced",
            max_iter=2000,
            random_state=42,
        ),
        cv=5,
    )),
])

print("  Training LinearSVC + TF-IDF bigrams (calibrated for probabilities) …")
pipeline.fit(X_train, y_train)
print("  Training complete.")

# ── Cross-validation (5-fold stratified) ────────────────────────────
print("\n  Running 5-fold cross-validation …")
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
cv_scores = cross_val_score(pipeline, X, y, cv=cv, scoring="accuracy", n_jobs=-1)
print(f"  CV Accuracy  : {cv_scores.mean()*100:.2f}% ± {cv_scores.std()*100:.2f}%")

# ── CV score bar chart ───────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(8, 4))
fold_colors = ["#4361EE", "#3ECFB2", "#F77F00", "#E63946", "#9B5DE5"]
bars = ax.bar([f"Fold {i+1}" for i in range(5)], cv_scores * 100,
              color=fold_colors, edgecolor="none", width=0.5)
ax.axhline(cv_scores.mean() * 100, color=FG, linestyle="--",
           linewidth=1.2, label=f"Mean = {cv_scores.mean()*100:.2f}%")
for bar, val in zip(bars, cv_scores):
    ax.text(bar.get_x() + bar.get_width()/2, val*100 + 0.3,
            f"{val*100:.1f}%", ha="center", fontsize=9, color=FG)
ax.set_title("5-Fold Cross-Validation Accuracy", fontsize=12, fontweight="bold", pad=12)
ax.set_ylabel("Accuracy (%)")
ax.set_ylim(0, 110)
ax.legend(fontsize=9)
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
save(fig, "05_cross_validation_scores.png")
print("  Cross-validation chart generated.")


# ════════════════════════════════════════════════════════════════════════
# STEP 5 ── EVALUATION ON HELD-OUT TEST SET
# ════════════════════════════════════════════════════════════════════════
print("\n" + "═"*60)
print("  STEP 5 │ Model Evaluation")
print("═"*60)

y_pred = pipeline.predict(X_test)
acc    = accuracy_score(y_test, y_pred)

print(f"\n  Test Accuracy : {acc*100:.2f}%\n")
print("  Per-class Report:")
report = classification_report(y_test, y_pred, target_names=label_list)
print(report)

# ── 5-A  Confusion Matrix ────────────────────────────────────────────
cm  = confusion_matrix(y_test, y_pred, labels=label_list)
fig, ax = plt.subplots(figsize=(9, 7))
sns.heatmap(
    cm, annot=True, fmt="d", cmap="Blues",
    xticklabels=label_list, yticklabels=label_list,
    linewidths=0.5, linecolor=BG,
    annot_kws={"size": 11},
    ax=ax,
)
ax.set_title(f"Confusion Matrix  (Test Accuracy: {acc*100:.1f}%)",
             fontsize=13, fontweight="bold", pad=14)
ax.set_xlabel("Predicted Label", fontsize=10)
ax.set_ylabel("True Label", fontsize=10)
plt.xticks(rotation=30, ha="right", fontsize=9)
plt.yticks(rotation=0, fontsize=9)
fig.tight_layout()
save(fig, "06_confusion_matrix.png")
print("  Confusion matrix chart generated.")

# ── 5-B  Per-class Precision / Recall / F1 bar chart ────────────────
from sklearn.metrics import precision_recall_fscore_support
precision, recall, f1, _ = precision_recall_fscore_support(
    y_test, y_pred, labels=label_list
)

x      = np.arange(len(label_list))
width  = 0.26
fig, ax = plt.subplots(figsize=(12, 5))
ax.bar(x - width, precision*100, width, label="Precision", color="#4361EE", edgecolor="none")
ax.bar(x,         recall*100,    width, label="Recall",    color="#3ECFB2", edgecolor="none")
ax.bar(x + width, f1*100,        width, label="F1-Score",  color="#F77F00", edgecolor="none")
ax.set_xticks(x)
ax.set_xticklabels(label_list, rotation=20, ha="right", fontsize=9)
ax.set_ylabel("Score (%)")
ax.set_ylim(0, 115)
ax.set_title("Precision / Recall / F1-Score per Category", fontsize=12, fontweight="bold", pad=12)
ax.legend(fontsize=9, framealpha=0.2)
ax.grid(axis="y", alpha=0.3)
ax.set_axisbelow(True)
fig.tight_layout()
save(fig, "07_precision_recall_f1.png")
print("  Precision/Recall/F1 chart generated.")

# ── 5-C  Top TF-IDF Features per Category ───────────────────────────
print("\n  Extracting top TF-IDF keywords per category …")
vectorizer_obj  = pipeline.named_steps["tfidf"]
classifier_obj  = pipeline.named_steps["clf"]
feature_names   = np.array(vectorizer_obj.get_feature_names_out())

# RandomForest doesn't have per-class coef_ like Logistic Regression.
# Use mean impurity decrease per feature × class probability instead.
# Simpler & accurate alternative: show top TF-IDF terms for each class.
fig, axes = plt.subplots(2, 3, figsize=(16, 9))
axes = axes.flatten()

for i, cat in enumerate(label_list):
    cat_docs  = df[df["category"] == cat]["message"]
    tfidf_mat = vectorizer_obj.transform(cat_docs)
    mean_tfidf = np.asarray(tfidf_mat.mean(axis=0)).flatten()
    top_idx    = mean_tfidf.argsort()[-15:][::-1]
    top_terms  = feature_names[top_idx]
    top_scores = mean_tfidf[top_idx]

    ax = axes[i]
    ax.barh(top_terms[::-1], top_scores[::-1],
            color=PALETTE.get(cat, "#888"), edgecolor="none")
    ax.set_title(cat, fontsize=10, fontweight="bold",
                 color=PALETTE.get(cat, FG), pad=6)
    ax.tick_params(labelsize=8)
    ax.grid(axis="x", alpha=0.3)
    ax.set_axisbelow(True)

fig.suptitle("Top 15 TF-IDF Keywords per Category", fontsize=13,
             fontweight="bold", y=1.01)
fig.tight_layout()
save(fig, "08_top_keywords_per_category.png")
print("  Top keywords chart generated.")


# ════════════════════════════════════════════════════════════════════════
# STEP 6 ── SAVE MODEL
# ════════════════════════════════════════════════════════════════════════
print("\n" + "═"*60)
print("  STEP 6 │ Saving Model")
print("═"*60)

# Save the full pipeline (vectorizer + classifier in one object)
joblib.dump(pipeline, "complaint_model.joblib")
# Also save vectorizer & classifier separately for Django compatibility
joblib.dump(pipeline.named_steps["tfidf"],  "complaint_vectorizer.joblib")
joblib.dump(pipeline.named_steps["clf"],    "complaint_classifier.joblib")

print("  complaint_model.joblib        ← full pipeline (recommended for Django)")
print("  complaint_vectorizer.joblib   ← TF-IDF vectorizer (standalone)")
print("  complaint_classifier.joblib   ← LinearSVC classifier (standalone)")


# ════════════════════════════════════════════════════════════════════════
# STEP 7 ── QUICK INFERENCE TEST
# ════════════════════════════════════════════════════════════════════════
print("\n" + "═"*60)
print("  STEP 7 │ Quick Inference Test")
print("═"*60)

test_cases = [
    ("The professor hasn't uploaded my final grade and exam feedback.",       "ACADEMIC"),
    ("I haven't received my financial aid disbursement for this semester.",   "FINANCIAL"),
    ("The cafeteria closes too early and the food options are very limited.",  "CAMPUS_LIFE"),
    ("I've been struggling with severe anxiety and the counseling waitlist is months long.", "HEALTH"),
    ("As an international student my visa paperwork keeps getting delayed.",  "INTERNATIONAL"),
    ("The career center never posts internship opportunities or job fairs.",  "OPPORTUNITIES"),
]

print(f"\n  {'INPUT TEXT':<55} {'PREDICTED':<15} {'EXPECTED':<15} {'OK?'}")
print("  " + "─"*97)
for text, expected in test_cases:
    pred = pipeline.predict([text])[0]
    ok   = "✓" if pred == expected else "✗"
    print(f"  {text[:54]:<55} {pred:<15} {expected:<15} {ok}")


# ════════════════════════════════════════════════════════════════════════
# DONE
# ════════════════════════════════════════════════════════════════════════
print("\n" + "═"*60)
print(f"  DONE │ Test Accuracy: {acc*100:.2f}%  │  CV: {cv_scores.mean()*100:.2f}% ± {cv_scores.std()*100:.2f}%")
print("  All charts saved to ./report/")
print("  Models saved to working directory.")
print("═"*60 + "\n")
