import pandas as pd

ratings = pd.read_csv("data/ratings.csv")
movies = pd.read_csv("data/movies.csv")

print("Ratings Dataset:")
print(ratings.head())

print("\nMovies Dataset:")
print(movies.head())

print("\nRatings Shape:", ratings.shape)
print("Movies Shape:", movies.shape)

print("\nMissing values in ratings:")
print(ratings.isnull().sum())

print("\nMissing values in movies:")
print(movies.isnull().sum())

print("\nDuplicate rows in ratings:", ratings.duplicated().sum())
print("Duplicate rows in movies:", movies.duplicated().sum())

ratings = ratings.drop_duplicates()
movies = movies.drop_duplicates()

movie_data = pd.merge(ratings, movies, on="movieId")

movie_data["timestamp"] = pd.to_datetime(movie_data["timestamp"], unit="s")

print("\nMerged Dataset:")
print(movie_data.head())

print("\nStatistical Summary:")
print(movie_data.describe())


print("Unique Users:", movie_data["userId"].nunique())
print("Unique Movies:", movie_data["movieId"].nunique())
print("Unique Genres:", movie_data["genres"].nunique())

popular_movies = movie_data.groupby("title")["rating"].count().sort_values(ascending=False)
print("Top 10 Most Rated Movies:")
print(popular_movies.head(10))

average_ratings = movie_data.groupby("title")["rating"].mean().sort_values(ascending=False)
print("Top 10 Highest Rated Movies:")
print(average_ratings.head(10))

active_users = movie_data.groupby("userId")["rating"].count().sort_values(ascending=False)
print("Top 10 Most Active Users:")
print(active_users.head(10))

user_item_matrix = movie_data.pivot_table(
    index="userId",
    columns="title",
    values="rating"
)

print("User-Item Matrix:")
print(user_item_matrix.head())

print("User-Item Matrix Shape:", user_item_matrix.shape)

total_possible = user_item_matrix.shape[0] * user_item_matrix.shape[1]
actual_ratings = user_item_matrix.count().sum()

sparsity = 1 - (actual_ratings / total_possible)
print("Sparsity:", sparsity)

user_item_filled = user_item_matrix.fillna(0)
