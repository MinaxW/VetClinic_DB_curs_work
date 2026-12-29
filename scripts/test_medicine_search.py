from time import perf_counter
from statistics import median

from sqlalchemy import func, or_

from app.core.db import Session
from app.models.medicine import Medicine


SEARCH_WORDS = [
    "таблетка",
    "капсула",
    "собакой",
    "антибиотики",
    "плюс",
    "животные"
]

REPEATS = 30


def run_test(session, word, use_fts):
    if use_fts:
        ts_query = func.plainto_tsquery("pg_catalog.russian", word)

        query = (
            session.query(Medicine.id, Medicine.name)
            .filter(Medicine.search_vector.op("@@")(ts_query))
        )
    else:
        pattern = f"%{word}%"

        query = (
            session.query(Medicine.id, Medicine.name)
            .filter(
                or_(
                    Medicine.name.ilike(pattern),
                    Medicine.form.ilike(pattern),
                    Medicine.manufacturer.ilike(pattern),
                )
            )
        )

    return query.all()


def benchmark(session, word, use_fts):
    # Прогрев
    for _ in range(3):
        run_test(session, word, use_fts)

    timings = []

    for _ in range(REPEATS):
        start = perf_counter()
        run_test(session, word, use_fts)
        timings.append((perf_counter() - start) * 1000)

    return median(timings)


def main():
    with Session() as session:
        for word in SEARCH_WORDS:
            fts_results = run_test(session, word, True)
            like_results = run_test(session, word, False)

            fts_ids = {row.id for row in fts_results}
            like_ids = {row.id for row in like_results}

            fts_time = benchmark(session, word, True)
            like_time = benchmark(session, word, False)

            print(f"\nПоисковый запрос: {word}")
            print(f"FTS:   {len(fts_ids)} результатов, {fts_time:.3f} мс")
            print(f"LIKE:  {len(like_ids)} результатов, {like_time:.3f} мс")

            print("Только FTS:", fts_ids - like_ids)
            print("Только LIKE:", like_ids - fts_ids)


if __name__ == "__main__":
    main()