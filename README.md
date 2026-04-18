# 💊 SafeMed AI — Self Medication Risk Analyzer

## 🚀 Overview

SafeMed AI is an intelligent clinical decision-support system designed to analyze the risks of self-medication.
It evaluates **drug interactions, food interactions, side effects, lifestyle risks, and medical conditions** to provide a structured safety report.

The system combines **rule-based logic, machine learning, and large language models (LLMs)** to deliver accurate and explainable recommendations.

---

## 🎯 Problem Statement

Self-medication can lead to:

* ⚠️ Dangerous drug interactions
* 🍽️ Food–drug conflicts
* 💊 Unexpected side effects
* 🩺 Increased risk due to existing conditions

SafeMed AI helps users **identify these risks before consuming medication**.

---

## 🧠 Key Features

✔ Drug–Drug Interaction Detection
✔ Food–Drug Interaction Analysis
✔ Side Effects Prediction
✔ Risk Score Calculation (Low / Moderate / High)
✔ AI-generated Clinical Explanation
✔ Voice Output (Text-to-Speech)
✔ Multilingual Support (English / Tamil)
✔ Smart Input Handling (Fuzzy Matching)
✔ Structured UI with Interactive Cards

---

## 🏗️ System Architecture

User Input → Preprocessing → AI Pipeline → Risk Calculation → LLM Explanation → UI Output

### Pipeline Components:

* Input Normalization
* Fuzzy Matching (drug correction)
* Interaction Checking
* Food Risk Analysis
* Side Effect Retrieval
* Risk Scoring
* RAG-based Knowledge Retrieval
* LLM Explanation Generation

---

## 🤖 Models & Technologies Used

### 🔹 LLM

* Llama 3.1 8B (via Groq API)

### 🔹 Embedding Model

* all-MiniLM-L6-v2 (Sentence Transformers)

### 🔹 Vector Database

* ChromaDB

### 🔹 Similarity Matching

* RapidFuzz (token_sort_ratio)

### 🔹 Translation

* Google Translate (deep-translator)

### 🔹 Text-to-Speech

* gTTS

---

## ⚙️ Tech Stack

* Python
* Streamlit (Frontend UI)
* Pandas (Data Processing)
* ChromaDB (Vector Storage)
* Groq API (LLM inference)

---

## 📂 Project Structure

```
SafeMedAI/
│
├── app.py
├── requirements.txt
├── dataset/
├── src/
│   ├── orchestrator.py
│   ├── interaction_checker.py
│   ├── food_agent.py
│   ├── side_effect_agent.py
│   ├── risk_calculator.py
│   ├── rag_index.py
│   ├── fuzzy_matcher.py
│   └── llm/
│       ├── groq_client.py
│       └── prompt_builder.py
```

---

## ▶️ Installation & Setup

### 1️⃣ Clone Repository

```
git clone https://github.com/YOUR_USERNAME/SafeMed-AI-Clean.git
cd SafeMed-AI-Clean
```

### 2️⃣ Create Virtual Environment

```
python -m venv venv
venv\Scripts\activate
```

### 3️⃣ Install Dependencies

```
pip install -r requirements.txt
```

### 4️⃣ Setup Environment Variables

Create a `.env` file in root:

```
GROQ_API_KEY=your_api_key_here
```

---

## ▶️ Run the Application

```
streamlit run app.py
```

---

## 📊 Example Input

* Current Medicines: warfarin, metformin
* New Medicine: ibuprofen
* Food: spinach, grapefruit
* Condition: diabetes

---

## 📤 Output

* ⚠️ Drug Interaction Warning
* 🍽️ Food Risk
* 💊 Side Effects
* 📊 Risk Score
* 🤖 AI Clinical Explanation
* 💡 Recommendations

---

## ⚠️ Disclaimer

This system is **not a medical diagnosis tool**.
It is intended for **educational and decision-support purposes only**.
Always consult a qualified healthcare professional before taking medication.

---

## 🔐 Security & Ethics

* API keys are stored securely using environment variables
* No personal data is stored
* System avoids providing direct medical prescriptions
* Designed for responsible AI usage

---

## 📈 Future Enhancements

* Integration with real-time medical APIs
* Mobile application version
* Personalized health tracking
* Advanced clinical dataset expansion

---

## 👨‍💻 Author

Omega Semmalai
MSc Decision and Computing sciences

---

## ⭐ If you like this project

Give it a ⭐ on GitHub!
