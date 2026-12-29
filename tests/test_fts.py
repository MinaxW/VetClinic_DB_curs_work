from sqlalchemy import text

from app.models.medicine import Medicine


def test_fts_search_finds_lexeme(session):
    # Создаём временную запись с уникальным текстом
    med = Medicine(
        name="уникальное название для поиска",
        form="таблетки",
        manufacturer="Тест",
        price=100,
        status="в наличии",
    )
    session.add(med)
    session.flush()

    # FTS-поиск по лексеме
    result = session.execute(text("""
        SELECT id, name FROM medicine
        WHERE search_vector @@ plainto_tsquery('russian', 'уникальный')
    """)).all()
    assert any(r.id == med.id for r in result), (
        "FTS не нашёл лексему «уникальный» в только что вставленной записи"
    )

    # Проверка, что поиск НЕ находит по несуществующему слову
    not_found = session.execute(text("""
        SELECT id FROM medicine
        WHERE search_vector @@ plainto_tsquery('russian', 'несуществующее_слово_xyz')
    """)).all()
    assert not any(r.id == med.id for r in not_found)