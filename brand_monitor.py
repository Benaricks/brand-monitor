import tweepy
import praw
import requests
import pandas as pd
import sqlite3
from textblob import TextBlob
import streamlit as st
import pyttsx3
import openai

# ====== CONFIG ======
BEARER_TOKEN = ""  # Optional: Your Twitter/X Bearer Token
OPENAI_API_KEY = "YOUR_OPENAI_API_KEY"
NEWSAPI_KEY = "YOUR_NEWSAPI_KEY"

# Reddit keys
REDDIT_CLIENT_ID = "YOUR_REDDIT_CLIENT_ID"
REDDIT_CLIENT_SECRET = "YOUR_REDDIT_CLIENT_SECRET"
REDDIT_USER_AGENT = "BrandMonitorApp"

openai.api_key = OPENAI_API_KEY

# Initialize engines
engine = pyttsx3.init()
engine.setProperty('rate', 160)
engine.setProperty('volume', 1.0)

# Twitter client (optional)
twitter_client = None
if BEARER_TOKEN.strip():
    try:
        twitter_client = tweepy.Client(bearer_token=BEARER_TOKEN)
    except:
        st.warning("Twitter API not available, skipping.")

# Reddit client
reddit = praw.Reddit(
    client_id=REDDIT_CLIENT_ID,
    client_secret=REDDIT_CLIENT_SECRET,
    user_agent=REDDIT_USER_AGENT
)

st.title("AI-Powered Multi-Source Brand Monitoring")
keyword = st.text_input("Enter a keyword or brand to monitor:", "Tesla")

if keyword.strip():
    all_posts = []

    # ===== 1. Fetch from Twitter (if available) =====
    if twitter_client:
        try:
            tweets = twitter_client.search_recent_tweets(
                query=f'"{keyword}" -is:retweet lang:en',
                max_results=5,
                tweet_fields=['created_at','text','author_id']
            )
            if tweets.data:
                for tweet in tweets.data:
                    all_posts.append(tweet.text)
        except tweepy.errors.Unauthorized:
            st.warning("Twitter Unauthorized: Check your Bearer Token.")
        except:
            st.warning("Twitter fetch failed.")

    # ===== 2. Fetch from Reddit =====
    try:
        for post in reddit.subreddit("all").search(keyword, limit=5):
            all_posts.append(post.title)
    except:
        st.warning("Reddit fetch failed.")

    # ===== 3. Fetch from NewsAPI =====
    try:
        url = f"https://newsapi.org/v2/everything?q={keyword}&sortBy=publishedAt&apiKey={NEWSAPI_KEY}"
        news_data = requests.get(url).json()
        for article in news_data.get('articles', [])[:5]:
            all_posts.append(article['title'])
    except:
        st.warning("NewsAPI fetch failed.")

    # ===== 4. Display & Analyze =====
    if all_posts:
        df = pd.DataFrame(all_posts, columns=["Post"])
        st.dataframe(df)

        # Sentiment Analysis
        sentiments = []
        for text in all_posts:
            polarity = TextBlob(text).sentiment.polarity
            if polarity > 0:
                sentiments.append("Positive")
            elif polarity < 0:
                sentiments.append("Negative")
            else:
                sentiments.append("Neutral")
        df["Sentiment"] = sentiments

        st.bar_chart(df["Sentiment"].value_counts())

        # ===== 5. AI Summary =====
        combined_text = " | ".join(all_posts[:10])
        prompt = f"Summarize what people are saying about {keyword}:\n{combined_text}"

        try:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=80
            )
            summary = response.choices[0].message['content']
            st.success(summary)

            engine.say(f"AI summary for {keyword}: {summary}")
            engine.runAndWait()
        except Exception as e:
            st.warning(f"AI summarization failed: {e}")
    else:
        st.warning("No data found from any source.")
else:
    st.info("Enter a keyword to start monitoring.")
