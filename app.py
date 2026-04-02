"""성경 워크시트 생성 웹 서버 (Groq API 사용)"""

import os
import json
import tempfile
from flask import Flask, render_template, request, send_file, jsonify
from groq import Groq
from pdf_generator import generate_worksheet_pdf

app = Flask(__name__)


SYSTEM_PROMPT = """당신은 중고등학생 대상 성경 워크시트 콘텐츠를 만드는 전문가입니다.
사용자가 성경 장을 알려주면, 아래 형식의 JSON을 반환하세요. JSON만 반환하고 다른 텍스트는 포함하지 마세요.

{
  "chapter_title": "창세기 1장",
  "icebreaker_question": "본문과 일상에 관련된 가벼운 아이스브레이커 질문 (중고등학생 수준, 1~2문장)",
  "main_passage_ref": "주요 본문 구절 범위 (예: 창세기 1:1-5)",
  "main_passage_text": "해당 구절의 개역개정 성경 본문 전체 텍스트",
  "application_question": "오늘 들은 본문을 내 삶에 적용할 수 있는 질문 (중고등학생이 공감할 수 있는 구체적인 질문, 2~3문장)",
  "memory_verse_ref": "암송 구절 참조 (예: 창세기 1:1)",
  "memory_verse_text": "암송할 구절 본문 (개역개정)"
}

규칙:
- 아이스브레이커 질문은 본문의 주제와 자연스럽게 연결되면서도 가벼운 질문이어야 합니다.
- 주요 본문은 해당 장에서 핵심 메시지를 담고 있는 3~5절을 선정하세요.
- 적용 질문은 중고등학생의 일상(학교, 친구, 가족, 꿈 등)과 연결되어야 합니다.
- 암송 구절은 해당 장에서 가장 핵심적인 1절을 선정하세요.
- 모든 성경 본문은 개역개정 번역을 사용하세요.
- 반드시 유효한 JSON만 반환하세요."""


def generate_content_with_groq(api_key, chapter_input):
    """Groq API로 워크시트 콘텐츠 생성"""
    client = Groq(api_key=api_key)

    chat_completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"{chapter_input}에 대한 워크시트 콘텐츠를 만들어주세요."}
        ],
        temperature=0.7,
        max_tokens=2000,
    )

    response_text = chat_completion.choices[0].message.content.strip()

    # JSON 파싱 (코드블록으로 감싸져 있을 수 있음)
    if "```" in response_text:
        lines = response_text.split("\n")
        json_lines = []
        in_block = False
        for line in lines:
            if line.strip().startswith("```") and not in_block:
                in_block = True
                continue
            elif line.strip().startswith("```") and in_block:
                break
            elif in_block:
                json_lines.append(line)
        response_text = "\n".join(json_lines)

    return json.loads(response_text)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    data = request.get_json()
    api_key = data.get("api_key", "").strip()
    chapter = data.get("chapter", "").strip()

    if not api_key:
        return jsonify({"error": "API 키를 입력해주세요."}), 400
    if not chapter:
        return jsonify({"error": "성경 장을 입력해주세요. (예: 창세기 1장)"}), 400

    try:
        content = generate_content_with_groq(api_key, chapter)

        fd, pdf_path = tempfile.mkstemp(suffix=".pdf")
        os.close(fd)
        generate_worksheet_pdf(content, pdf_path)

        filename = f"{content.get('chapter_title', chapter)}_워크시트.pdf"

        return send_file(
            pdf_path,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename,
        )

    except json.JSONDecodeError:
        return jsonify({"error": "AI 응답을 처리하는 중 오류가 발생했습니다. 다시 시도해주세요."}), 500
    except Exception as e:
        error_msg = str(e)
        if "authentication" in error_msg.lower() or "api key" in error_msg.lower() or "401" in error_msg:
            return jsonify({"error": "API 키가 올바르지 않습니다. 다시 확인해주세요."}), 401
        if "rate" in error_msg.lower() or "429" in error_msg:
            return jsonify({"error": "API 요청 한도를 초과했습니다. 잠시 후 다시 시도해주세요."}), 429
        return jsonify({"error": f"오류가 발생했습니다: {error_msg}"}), 500


if __name__ == "__main__":
    print("=" * 50)
    print("  성경 워크시트 생성 프로그램")
    print("  브라우저에서 http://localhost:5000 접속하세요")
    print("=" * 50)
    app.run(debug=True, port=5000)
