-- Запускать под суперпользователем postgres.
-- Предполагает, что БД "VetClinic_course_project" уже создана.


-- 1. Роли. Пароли демонстрационные
CREATE ROLE app_user LOGIN PASSWORD 'apppass';
CREATE ROLE app_admin LOGIN PASSWORD 'admpass';
CREATE ROLE app_readonly LOGIN PASSWORD 'ropass';


-- 2. Наследование: app_admin — член app_user
-- (получает DML-права app_user автоматически, INHERIT по умолчанию)
GRANT app_user TO app_admin;


-- 3. Подключение к БД
GRANT CONNECT ON DATABASE "VetClinic_course_project"
    TO app_user, app_admin, app_readonly;


-- 4. Права на схему public
-- USAGE — «видеть» объекты; CREATE — создавать свои (нужно app_admin)
GRANT USAGE ON SCHEMA public TO app_user, app_readonly;
GRANT USAGE, CREATE ON SCHEMA public TO app_admin;


-- 5. Права на существующие таблицы
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_user;
GRANT TRUNCATE ON ALL TABLES IN SCHEMA public TO app_admin;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO app_readonly;


-- 6. Права на существующие последовательности
-- (нужны, чтобы работали SERIAL / IDENTITY при INSERT)
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_user;
GRANT USAGE, SELECT, UPDATE ON ALL SEQUENCES IN SCHEMA public TO app_admin;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO app_readonly;


-- 7. Права на БУДУЩИЕ объекты, создаваемые app_admin
-- миграции выполняются под app_admin — поэтому FOR ROLE app_admin)
ALTER DEFAULT PRIVILEGES FOR ROLE app_admin IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO app_user;
ALTER DEFAULT PRIVILEGES FOR ROLE app_admin IN SCHEMA public
    GRANT SELECT ON TABLES TO app_readonly;

ALTER DEFAULT PRIVILEGES FOR ROLE app_admin IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO app_user;
ALTER DEFAULT PRIVILEGES FOR ROLE app_admin IN SCHEMA public
    GRANT SELECT ON SEQUENCES TO app_readonly;

-- для бекапа: выдача прав чтения на все объекты
GRANT pg_read_all_data TO app_user;

-- 8. Смена владельца существующих таблиц/последовательностей на app_admin
-- Нужно, если первая миграция была применена под postgres.
-- Иначе app_admin не сможет делать ALTER/DROP в следующих миграциях.
DO $$
DECLARE r record;
BEGIN
    FOR r IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
        EXECUTE format('ALTER TABLE public.%I OWNER TO app_admin', r.tablename);
    END LOOP;
    FOR r IN SELECT sequencename FROM pg_sequences WHERE schemaname = 'public' LOOP
        EXECUTE format('ALTER SEQUENCE public.%I OWNER TO app_admin', r.sequencename);
    END LOOP;
END $$;