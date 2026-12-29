from pathlib import Path

import pandas as pd
from flask import Flask, render_template, request
from urllib.parse import quote


app = Flask(__name__)


# 取得目前 app.py 所在的資料夾
BASE_DIR = Path(__file__).resolve().parent

# 全校課程 CSV
CSV_FILE = BASE_DIR / "ncu_all_courses.csv"

# 單次查詢最多顯示幾筆
MAX_RESULTS = 50


def load_courses():
    """
    讀取全校課程資料。
    """
    if not CSV_FILE.exists():
        raise FileNotFoundError(
            f"找不到資料檔案：{CSV_FILE}"
        )

    df = pd.read_csv(
        CSV_FILE,
        encoding="utf-8-sig",
    )

    expected_columns = [
        "course_code",
        "course_name",
        "teacher_name",
        "class_times",
        "credit",
        "department_name",
        "course_type",
    ]

    for column in expected_columns:
        if column not in df.columns:
            df[column] = ""

    # 避免空值顯示成 NaN
    df = df.fillna("")

    print(
        f"目前載入 {len(df)} 筆課程資料："
        f"{CSV_FILE.name}"
    )

    return df


def contains_keyword(series, keyword):
    """
    檢查欄位是否包含關鍵字。
    regex=False 可避免特殊符號造成正規表示式問題。
    """
    return series.astype(str).str.contains(
        keyword,
        case=False,
        na=False,
        regex=False,
    )


def search_courses(
    df,
    course_name="",
    teacher_name="",
    course_code="",
):
    course_name = str(course_name).strip()
    teacher_name = str(teacher_name).strip()
    course_code = str(course_code).strip()

    if not course_name and not teacher_name and not course_code:
        return pd.DataFrame(
            columns=df.columns
        )

    mask = pd.Series(
        False,
        index=df.index,
    )

    if course_name:
        mask = mask | contains_keyword(
            df["course_name"],
            course_name,
        )

    if teacher_name:
        mask = mask | contains_keyword(
            df["teacher_name"],
            teacher_name,
        )

    if course_code:
        mask = mask | contains_keyword(
            df["course_code"],
            course_code,
        )

    return df[mask].copy()


def build_review_links(course):
    course_name = str(
        course.get("course_name", "")
    ).strip()

    teacher_name = str(
        course.get("teacher_name", "")
    ).strip()

    query_parts = [
        "中央大學",
        course_name,
        teacher_name,
    ]

    query = " ".join(
        part
        for part in query_parts
        if part
    )

    encoded_query = quote(query)

    return {
        "dcard_search_url": (
            "https://www.google.com/search?"
            "q=site%3Adcard.tw+"
            f"{encoded_query}"
        ),
        "review_search_url": (
            "https://www.google.com/search?"
            f"q={encoded_query}+課程評價"
        ),
    }


@app.route("/", methods=["GET", "POST"])
def index():
    """
    GET：顯示搜尋表單
    POST：處理搜尋並顯示結果
    """

    results = []
    searched = False

    course_name = ""
    teacher_name = ""
    department_name = ""
    course_code = ""

    # 預設值，避免 GET 時模板找不到變數
    total_count = 0
    displayed_count = 0
    truncated = False

    if request.method == "POST":
        searched = True

        course_name = request.form.get(
            "course_name",
            "",
        ).strip()

        teacher_name = request.form.get(
            "teacher_name",
            "",
        ).strip()

        department_name = request.form.get(
            "department_name",
            "",
        ).strip()

        course_code = request.form.get(
            "course_code",
            "",
        ).strip()

        try:
            df = load_courses()

            # 先搜尋，取得完整結果
            result_df = search_courses(
                df,
                course_name=course_name,
                teacher_name=teacher_name,
                department_name=department_name,
                course_code=course_code,
            )

            # 再統計總數
            total_count = len(result_df)

            # 最後才限制顯示筆數
            limited_df = result_df.head(
                MAX_RESULTS
            )

            displayed_count = len(limited_df)

            truncated = (
                total_count > displayed_count
            )

            results = limited_df.to_dict(
            orient="records"
            )

            for course in results:
                course["course_id"] = make_course_id(
                    course
            )

            for course in results:
                course.update(
                    build_review_links(course)
                )

            print("收到搜尋：")
            print("課程名稱：", course_name)
            print("教師名稱：", teacher_name)
            print("開課系所：", department_name)
            print("課程代碼：", course_code)
            print("符合總數：", total_count)
            print("顯示筆數：", displayed_count)

        except FileNotFoundError as error:
            print(error)

            return (
                f"<h1>找不到課程資料</h1>"
                f"<p>{error}</p>",
                500,
            )

    return render_template(
        "index.html",
        results=results,
        searched=searched,
        total_count=total_count,
        displayed_count=displayed_count,
        truncated=truncated,
        course_name=course_name,
        teacher_name=teacher_name,
        department_name=department_name,
        course_code=course_code,
    )
def make_course_id(course):
    values = [
        course.get("course_code", ""),
        course.get("course_name", ""),
        course.get("teacher_name", ""),
        course.get("class_times", ""),
    ]

    return "|".join(
        str(value).strip()
        for value in values
    )
@app.route("/interest")
def interest_list():
    return render_template(
        "interest.html"
    )


if __name__ == "__main__":
    app.run(
        debug=True,
    )
