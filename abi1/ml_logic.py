from textblob import TextBlob
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def analyze_answer(user_answer, model_keywords):
    """
    Analyzes the user answer against model keywords/answer using NLP.
    Returns:
        sentiment_score (float): -1.0 to 1.0 (TextBlob polarity)
        relevance_score (float): 0.0 to 100.0 (Cosine Similarity)
        feedback (str): Text feedback
    """
    if not user_answer:
        return 0, 0, "No answer provided."

    # 1. Sentiment Analysis
    blob = TextBlob(user_answer)
    sentiment_score = blob.sentiment.polarity # -1 to 1

    # 2. Relevance Analysis
    if not model_keywords:
        relevance_score = 50.0 # Default if no model answer
    else:
        documents = [model_keywords, user_answer]
        tfidf_vectorizer = TfidfVectorizer().fit_transform(documents)
        similarity_matrix = cosine_similarity(tfidf_vectorizer[0:1], tfidf_vectorizer[1:2])
        relevance_score = similarity_matrix[0][0] * 100 # Convert to percentage

    # 3. Feedback Generation
    feedback = []
    if sentiment_score < 0:
        feedback.append("Your tone seemed negative. Try to be more positive.")
    if relevance_score < 40:
        feedback.append("The answer didn't seem very relevant to the keywords.")
    elif relevance_score > 80:
        feedback.append("Excellent answer! Highly relevant.")
    
    if not feedback:
        feedback.append("Good answer.")

    return sentiment_score, relevance_score, " ".join(feedback)
