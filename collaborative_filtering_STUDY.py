"""
================================================================================
STUDY ONLY — User–User Collaborative Filtering (NOT used in the delivered app)
================================================================================
The production demo uses SVD + cold-start popularity. Below is the Module 4 style
user–user CF you built earlier, kept here line-by-line as comments so you can read
it beside `recommender.py` without slowing startup (cosine similarity is heavy).

Concept recap:
- Build user–item matrix (users × movies), fill NaNs with 0 for similarity only.
- cosine_similarity(users) → who behaves similarly.
- Recommend movies that similar users rated highly but the target user has not rated.

# --- Example implementation (commented) ---
#
# import pandas as pd
# from sklearn.metrics.pairwise import cosine_similarity
#
# ratings = pd.read_csv("data/ratings.csv")
# movies = pd.read_csv("data/movies.csv")
# movie_data = pd.merge(ratings, movies, on="movieId")
#
# user_item_matrix = movie_data.pivot_table(
#     index="userId",
#     columns="title",
#     values="rating",
# )
# user_item_filled = user_item_matrix.fillna(0)
#
# user_similarity = cosine_similarity(user_item_filled)
# user_similarity_df = pd.DataFrame(
#     user_similarity,
#     index=user_item_matrix.index,
#     columns=user_item_matrix.index,
# )
#
#
# def find_similar_users(user_id, top_n=5):
#     similar_users = user_similarity_df[user_id].sort_values(ascending=False)
#     similar_users = similar_users.drop(user_id)
#     return similar_users.head(top_n)
#
#
# def recommend_movies(user_id, top_n=5):
#     similar_users = find_similar_users(user_id)
#     watched_movies = user_item_matrix.loc[user_id].dropna().index.tolist()
#     recommendations = {}
#     for similar_user in similar_users.index:
#         similar_user_movies = user_item_matrix.loc[similar_user].dropna()
#         for movie, rating in similar_user_movies.items():
#             if movie not in watched_movies:
#                 recommendations[movie] = recommendations.get(movie, 0) + rating
#     recommended_movies = sorted(
#         recommendations.items(),
#         key=lambda x: x[1],
#         reverse=True,
#     )
#     return recommended_movies[:top_n]

Interview bite:
- CF shines when users overlap on items; it struggles with extreme sparsity and cold start,
  which is why latent-factor models (SVD) and popularity fallbacks are standard in products.
================================================================================
"""
