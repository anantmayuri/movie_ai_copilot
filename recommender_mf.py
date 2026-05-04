import numpy as np
import pandas as pd

ratings = pd.read_csv("data/ratings.csv")

# Keep only required columns
ratings = ratings[['userId', 'movieId', 'rating']]

# Convert IDs to continuous indices
user_ids = ratings['userId'].unique()
movie_ids = ratings['movieId'].unique()

user_to_index = {u: i for i, u in enumerate(user_ids)}
movie_to_index = {m: i for i, m in enumerate(movie_ids)}

n_users = len(user_ids)
n_movies = len(movie_ids)

# number of latent features (important hyperparameter)
k = 10

np.random.seed(42)

# User matrix (U)
U = np.random.normal(scale=1./k, size=(n_users, k))

# Movie matrix (V)
V = np.random.normal(scale=1./k, size=(n_movies, k))

def predict(user, movie):
    return np.dot(U[user], V[movie])

def compute_error():
    error = 0

    for _, row in ratings.iterrows():
        u = user_to_index[row['userId']]
        i = movie_to_index[row['movieId']]
        r = row['rating']

        pred = predict(u, i)

        error += (r - pred) ** 2

    return error


learning_rate = 0.01
epochs = 10

for epoch in range(epochs):
    for _, row in ratings.iterrows():

        u = user_to_index[row['userId']]
        i = movie_to_index[row['movieId']]
        r = row['rating']

        pred = predict(u, i)
        err = r - pred

        # Update rules
U[u] += learning_rate * err * V[i]
V[i] += learning_rate * err * U[u]

print(f"Epoch {epoch+1}, Error: {compute_error()}")

def recommend(user_id, top_n=5):
    u = user_to_index[user_id]

    scores = []

    for movie_id in movie_ids:
        i = movie_to_index[movie_id]
        score = predict(u, i)
        scores.append((movie_id, score))

    scores.sort(key=lambda x: x[1], reverse=True)

    return scores[:top_n]