import pandas as pd
from surprise import Dataset, Reader, SVD, accuracy
from surprise.model_selection import train_test_split

# --- Step 1: Load ratings (MovieLens: userId, movieId, rating) ---
ratings = pd.read_csv("data/ratings.csv")
movies = pd.read_csv("data/movies.csv")

# Surprise expects columns named user, item, rating (names are convention)
data_df = ratings[["userId", "movieId", "rating"]].copy()
data_df.columns = ["user", "item", "rating"]

# --- Step 2: Reader = rating scale ---
reader = Reader(rating_scale=(0.5, 5.0))

# --- Step 3: Build Surprise dataset ---
data = Dataset.load_from_df(data_df, reader)

# --- Step 4: Train / test split (for RMSE) ---
trainset, testset = train_test_split(data, test_size=0.2, random_state=42)

# --- Step 5: Model (latent factors + biases) ---
model = SVD(n_factors=20, n_epochs=20, lr_all=0.005, reg_all=0.02, random_state=42)
model.fit(trainset)

# --- Step 6: Evaluate ---
predictions = model.test(testset)
rmse = accuracy.rmse(predictions, verbose=True)

# --- Step 7: Recommend for one user (score unseen items) ---
def recommend_svd(user_id, top_n=10):
    # Items this user rated in TRAINING set (use full data for production)
    rated_items = set(data_df.loc[data_df["user"] == user_id, "item"])

    candidates = []
    for movie_id in data_df["item"].unique():
        if movie_id in rated_items:
            continue
        pred = model.predict(user_id, movie_id)
        candidates.append((movie_id, pred.est))

    candidates.sort(key=lambda x: x[1], reverse=True)
    top = candidates[:top_n]

    id_to_title = movies.set_index("movieId")["title"].to_dict()
    return [(id_to_title.get(mid, mid), score) for mid, score in top]

if __name__ == "__main__":
    print("RMSE on holdout:", rmse)
    print(recommend_svd(1, top_n=5))