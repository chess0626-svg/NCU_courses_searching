import requests
import pandas as pd
from datetime import datetime


DATA_URL = (
    "https://ncucf-data.s3.amazonaws.com/"
    "data/dynamic/all.json"
)

OUTPUT_FILE = "ncu_all_courses.csv"


def format_list(value):
    """
    將清單轉成可顯示的文字。
    """
    if not value:
        return ""

    if isinstance(value, list):
        return "、".join(
            str(item).strip()
            for item in value
            if str(item).strip()
        )

    return str(value).strip()


def download_data():
    response = requests.get(
        DATA_URL,
        timeout=30,
    )

    response.raise_for_status()

    return response.json()


def build_department_map(data):
    """
    建立：
    departmentId -> departmentName
    """
    department_map = {}

    for department in data.get("departments", []):
        department_id = department.get(
            "departmentId",
            "",
        )

        department_name = department.get(
            "departmentName",
            "",
        )

        if department_id:
            department_map[department_id] = (
                department_name
            )

    return department_map


def extract_all_courses(data, department_map):
    """
    擷取全校課程。
    """
    rows = []

    for course in data.get("courses", []):
        department_ids = course.get(
            "departmentIds",
            [],
        )

        department_names = [
            department_map.get(
                department_id,
                department_id,
            )
            for department_id in department_ids
        ]

        rows.append(
            {
                "course_code": course.get(
                    "classNo",
                    "",
                ),
                "course_name": course.get(
                    "title",
                    "",
                ),
                "teacher_name": format_list(
                    course.get(
                        "teachers",
                        [],
                    )
                ),
                "class_times": format_list(
                    course.get(
                        "classTimes",
                        [],
                    )
                ),
                "credit": course.get(
                    "credit",
                    "",
                ),
                "department_name": format_list(
                    department_names
                ),
                "course_type": course.get(
                    "courseType",
                    "",
                ),
            }
        )

    return rows


def main():
    print("開始下載全校課程資料……")

    data = download_data()

    print("資料下載成功")
    print(
        "來源資料最後更新時間：",
        data.get("LAST_UPDATE_TIME"),
    )

    department_map = build_department_map(data)

    rows = extract_all_courses(
        data,
        department_map,
    )

    if not rows:
        print("沒有找到任何課程")
        return

    df = pd.DataFrame(rows)

    df = df.drop_duplicates()

    df = df[
        df["course_name"]
        .astype(str)
        .str.strip()
        != ""
    ]

    df.insert(
        0,
        "source_url",
        DATA_URL,
    )

    df.insert(
        1,
        "source_updated_at",
        data.get(
            "LAST_UPDATE_TIME",
            "",
        ),
    )

    df.insert(
        2,
        "fetched_at",
        datetime.now().isoformat(
            timespec="seconds"
        ),
    )

    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig",
    )

    print()
    print(f"成功擷取 {len(df)} 筆全校課程")
    print(f"CSV 已儲存到：{OUTPUT_FILE}")
    print()
    print("欄位：")
    print(df.columns.tolist())
    print()
    print("前 10 筆資料：")
    print(df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
