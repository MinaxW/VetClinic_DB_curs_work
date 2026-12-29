--
-- PostgreSQL database dump
--

\restrict TH3xw7PSiXxRyT02IGz58lT2xWeHflAu298TuYoWQpmEn7Uv2imrSsvhSCv5R6A

-- Dumped from database version 19.0
-- Dumped by pg_dump version 19.0

-- Started on 2026-12-29 18:28:40

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- TOC entry 263 (class 1255 OID 18610)
-- Name: medicine_search_vector_update(); Type: FUNCTION; Schema: public; Owner: app_admin
--

CREATE FUNCTION public.medicine_search_vector_update() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
        BEGIN
            NEW.search_vector :=
                setweight(
                    to_tsvector(
                        'pg_catalog.russian',
                        coalesce(NEW.name, '')
                    ),
                    'A'
                )
                ||
                setweight(
                    to_tsvector(
                        'pg_catalog.russian',
                        coalesce(NEW.form, '')
                    ),
                    'B'
                )
                ||
                setweight(
                    to_tsvector(
                        'pg_catalog.russian',
                        coalesce(NEW.manufacturer, '')
                    ),
                    'C'
                );

            RETURN NEW;
        END;
        $$;


ALTER FUNCTION public.medicine_search_vector_update() OWNER TO app_admin;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- TOC entry 225 (class 1259 OID 16682)
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


ALTER TABLE public.alembic_version OWNER TO app_admin;

--
-- TOC entry 236 (class 1259 OID 17727)
-- Name: appointment; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.appointment (
    id integer NOT NULL,
    pet_id integer NOT NULL,
    vet_id integer NOT NULL,
    scheduled_at timestamp without time zone NOT NULL,
    status character varying(20) DEFAULT 'запланирована'::character varying NOT NULL,
    CONSTRAINT ck_appointment_status CHECK (((status)::text = ANY ((ARRAY['запланирована'::character varying, 'отменена'::character varying, 'завершена'::character varying, 'неявка'::character varying])::text[])))
);


ALTER TABLE public.appointment OWNER TO app_admin;

--
-- TOC entry 235 (class 1259 OID 17726)
-- Name: appointment_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.appointment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.appointment_id_seq OWNER TO app_admin;

--
-- TOC entry 5251 (class 0 OID 0)
-- Dependencies: 235
-- Name: appointment_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.appointment_id_seq OWNED BY public.appointment.id;


--
-- TOC entry 260 (class 1259 OID 18527)
-- Name: backup_log; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.backup_log (
    id integer NOT NULL,
    started_at timestamp without time zone DEFAULT now() NOT NULL,
    finished_at timestamp without time zone,
    filename character varying(255) NOT NULL,
    status character varying(20) NOT NULL,
    error_text text,
    size_bytes bigint,
    CONSTRAINT ck_backup_log_status CHECK (((status)::text = ANY ((ARRAY['running'::character varying, 'success'::character varying, 'failed'::character varying])::text[])))
);


ALTER TABLE public.backup_log OWNER TO app_admin;

--
-- TOC entry 259 (class 1259 OID 18526)
-- Name: backup_log_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.backup_log_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.backup_log_id_seq OWNER TO app_admin;

--
-- TOC entry 5254 (class 0 OID 0)
-- Dependencies: 259
-- Name: backup_log_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.backup_log_id_seq OWNED BY public.backup_log.id;


--
-- TOC entry 246 (class 1259 OID 18196)
-- Name: breed; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.breed (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    species_id integer NOT NULL
);


ALTER TABLE public.breed OWNER TO app_admin;

--
-- TOC entry 245 (class 1259 OID 18195)
-- Name: breed_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.breed_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.breed_id_seq OWNER TO app_admin;

--
-- TOC entry 5257 (class 0 OID 0)
-- Dependencies: 245
-- Name: breed_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.breed_id_seq OWNED BY public.breed.id;


--
-- TOC entry 248 (class 1259 OID 18213)
-- Name: diagnosis; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.diagnosis (
    id integer NOT NULL,
    name character varying(500) NOT NULL
);


ALTER TABLE public.diagnosis OWNER TO app_admin;

--
-- TOC entry 247 (class 1259 OID 18212)
-- Name: diagnosis_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.diagnosis_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.diagnosis_id_seq OWNER TO app_admin;

--
-- TOC entry 5260 (class 0 OID 0)
-- Dependencies: 247
-- Name: diagnosis_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.diagnosis_id_seq OWNED BY public.diagnosis.id;


--
-- TOC entry 262 (class 1259 OID 18581)
-- Name: import_log; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.import_log (
    id integer NOT NULL,
    filename character varying(255) NOT NULL,
    started_at timestamp without time zone DEFAULT now() NOT NULL,
    finished_at timestamp without time zone,
    status character varying(20) NOT NULL,
    total_rows integer DEFAULT 0 NOT NULL,
    imported_rows integer DEFAULT 0 NOT NULL,
    rejected_rows integer DEFAULT 0 NOT NULL,
    error_text text,
    protocol_path character varying(500),
    CONSTRAINT ck_import_log_status CHECK (((status)::text = ANY ((ARRAY['running'::character varying, 'success'::character varying, 'partial'::character varying, 'failed'::character varying])::text[])))
);


ALTER TABLE public.import_log OWNER TO app_admin;

--
-- TOC entry 261 (class 1259 OID 18580)
-- Name: import_log_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.import_log_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.import_log_id_seq OWNER TO app_admin;

--
-- TOC entry 5263 (class 0 OID 0)
-- Dependencies: 261
-- Name: import_log_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.import_log_id_seq OWNED BY public.import_log.id;


--
-- TOC entry 250 (class 1259 OID 18347)
-- Name: medicine; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.medicine (
    id integer NOT NULL,
    name character varying(200) NOT NULL,
    form character varying(100) NOT NULL,
    manufacturer character varying(200) NOT NULL,
    price numeric(10,2) NOT NULL,
    status character varying(30) DEFAULT 'в наличии'::character varying NOT NULL,
    search_vector tsvector NOT NULL,
    CONSTRAINT ck_medicine_price CHECK ((price >= (0)::numeric)),
    CONSTRAINT ck_medicine_status CHECK (((status)::text = ANY ((ARRAY['в наличии'::character varying, 'нет в наличии'::character varying, 'снято'::character varying])::text[])))
);


ALTER TABLE public.medicine OWNER TO app_admin;

--
-- TOC entry 249 (class 1259 OID 18346)
-- Name: medicine_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.medicine_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.medicine_id_seq OWNER TO app_admin;

--
-- TOC entry 5266 (class 0 OID 0)
-- Dependencies: 249
-- Name: medicine_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.medicine_id_seq OWNED BY public.medicine.id;


--
-- TOC entry 227 (class 1259 OID 17640)
-- Name: owner; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.owner (
    id integer NOT NULL,
    full_name character varying(200) NOT NULL,
    phone character varying(30) NOT NULL,
    email character varying(255),
    address character varying(500),
    CONSTRAINT ck_owner_phone_format CHECK (((phone)::text ~ '^\+7[0-9]{10}$'::text))
);


ALTER TABLE public.owner OWNER TO app_admin;

--
-- TOC entry 226 (class 1259 OID 17639)
-- Name: owner_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.owner_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.owner_id_seq OWNER TO app_admin;

--
-- TOC entry 5269 (class 0 OID 0)
-- Dependencies: 226
-- Name: owner_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.owner_id_seq OWNED BY public.owner.id;


--
-- TOC entry 233 (class 1259 OID 17689)
-- Name: pet; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.pet (
    id integer NOT NULL,
    owner_id integer NOT NULL,
    name character varying(100) NOT NULL,
    gender character varying(10) NOT NULL,
    age integer,
    species_id integer NOT NULL,
    breed_id integer,
    CONSTRAINT ck_pet_age_non_negative CHECK (((age IS NULL) OR (age >= 0))),
    CONSTRAINT ck_pet_gender CHECK (((gender)::text = ANY ((ARRAY['М'::character varying, 'Ж'::character varying])::text[])))
);


ALTER TABLE public.pet OWNER TO app_admin;

--
-- TOC entry 232 (class 1259 OID 17688)
-- Name: pet_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.pet_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pet_id_seq OWNER TO app_admin;

--
-- TOC entry 5272 (class 0 OID 0)
-- Dependencies: 232
-- Name: pet_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.pet_id_seq OWNED BY public.pet.id;


--
-- TOC entry 254 (class 1259 OID 18381)
-- Name: receipt; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.receipt (
    id integer NOT NULL,
    visit_id integer NOT NULL
);


ALTER TABLE public.receipt OWNER TO app_admin;

--
-- TOC entry 253 (class 1259 OID 18380)
-- Name: receipt_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.receipt_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.receipt_id_seq OWNER TO app_admin;

--
-- TOC entry 5275 (class 0 OID 0)
-- Dependencies: 253
-- Name: receipt_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.receipt_id_seq OWNED BY public.receipt.id;


--
-- TOC entry 258 (class 1259 OID 18416)
-- Name: receipt_item; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.receipt_item (
    id integer NOT NULL,
    receipt_id integer NOT NULL,
    service_id integer,
    medicine_id integer,
    quantity integer NOT NULL,
    price numeric(10,2) NOT NULL,
    CONSTRAINT ck_receipt_item_price CHECK ((price >= (0)::numeric)),
    CONSTRAINT ck_receipt_item_quantity CHECK ((quantity > 0)),
    CONSTRAINT ck_receipt_item_xor_target CHECK (((service_id IS NOT NULL) <> (medicine_id IS NOT NULL)))
);


ALTER TABLE public.receipt_item OWNER TO app_admin;

--
-- TOC entry 257 (class 1259 OID 18415)
-- Name: receipt_item_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.receipt_item_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.receipt_item_id_seq OWNER TO app_admin;

--
-- TOC entry 5278 (class 0 OID 0)
-- Dependencies: 257
-- Name: receipt_item_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.receipt_item_id_seq OWNED BY public.receipt_item.id;


--
-- TOC entry 240 (class 1259 OID 17822)
-- Name: role; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.role (
    id integer NOT NULL,
    name character varying(50) NOT NULL
);


ALTER TABLE public.role OWNER TO app_admin;

--
-- TOC entry 239 (class 1259 OID 17821)
-- Name: role_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.role_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.role_id_seq OWNER TO app_admin;

--
-- TOC entry 5281 (class 0 OID 0)
-- Dependencies: 239
-- Name: role_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.role_id_seq OWNED BY public.role.id;


--
-- TOC entry 252 (class 1259 OID 18366)
-- Name: service; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.service (
    id integer NOT NULL,
    name character varying(200) NOT NULL,
    price numeric(10,2) NOT NULL,
    status character varying(30) DEFAULT 'доступна'::character varying NOT NULL,
    CONSTRAINT ck_service_price CHECK ((price >= (0)::numeric)),
    CONSTRAINT ck_service_status CHECK (((status)::text = ANY ((ARRAY['доступна'::character varying, 'не предоставляется'::character varying])::text[])))
);


ALTER TABLE public.service OWNER TO app_admin;

--
-- TOC entry 251 (class 1259 OID 18365)
-- Name: service_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.service_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.service_id_seq OWNER TO app_admin;

--
-- TOC entry 5284 (class 0 OID 0)
-- Dependencies: 251
-- Name: service_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.service_id_seq OWNED BY public.service.id;


--
-- TOC entry 229 (class 1259 OID 17657)
-- Name: specialization; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.specialization (
    id integer NOT NULL,
    name character varying(100) NOT NULL
);


ALTER TABLE public.specialization OWNER TO app_admin;

--
-- TOC entry 228 (class 1259 OID 17656)
-- Name: specialization_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.specialization_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.specialization_id_seq OWNER TO app_admin;

--
-- TOC entry 5287 (class 0 OID 0)
-- Dependencies: 228
-- Name: specialization_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.specialization_id_seq OWNED BY public.specialization.id;


--
-- TOC entry 244 (class 1259 OID 18185)
-- Name: species; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.species (
    id integer NOT NULL,
    name character varying(100) NOT NULL
);


ALTER TABLE public.species OWNER TO app_admin;

--
-- TOC entry 243 (class 1259 OID 18184)
-- Name: species_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.species_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.species_id_seq OWNER TO app_admin;

--
-- TOC entry 5290 (class 0 OID 0)
-- Dependencies: 243
-- Name: species_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.species_id_seq OWNED BY public.species.id;


--
-- TOC entry 242 (class 1259 OID 17833)
-- Name: users; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.users (
    id integer NOT NULL,
    login character varying(100) NOT NULL,
    password_hash character varying(255) NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    role_id integer NOT NULL
);


ALTER TABLE public.users OWNER TO app_admin;

--
-- TOC entry 241 (class 1259 OID 17832)
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.users_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.users_id_seq OWNER TO app_admin;

--
-- TOC entry 5293 (class 0 OID 0)
-- Dependencies: 241
-- Name: users_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.users_id_seq OWNED BY public.users.id;


--
-- TOC entry 231 (class 1259 OID 17668)
-- Name: vet; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.vet (
    id integer NOT NULL,
    full_name character varying(200) NOT NULL,
    phone character varying(30) NOT NULL,
    email character varying(255) NOT NULL,
    status character varying(20) DEFAULT 'работает'::character varying NOT NULL,
    user_id integer,
    CONSTRAINT ck_vet_phone_format CHECK (((phone)::text ~ '^\+7[0-9]{10}$'::text)),
    CONSTRAINT ck_vet_status CHECK (((status)::text = ANY ((ARRAY['работает'::character varying, 'уволен'::character varying, 'отпуск'::character varying, 'больничный'::character varying])::text[])))
);


ALTER TABLE public.vet OWNER TO app_admin;

--
-- TOC entry 256 (class 1259 OID 18397)
-- Name: vet_conclusion; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.vet_conclusion (
    id integer NOT NULL,
    visit_id integer NOT NULL,
    text text NOT NULL
);


ALTER TABLE public.vet_conclusion OWNER TO app_admin;

--
-- TOC entry 255 (class 1259 OID 18396)
-- Name: vet_conclusion_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.vet_conclusion_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.vet_conclusion_id_seq OWNER TO app_admin;

--
-- TOC entry 5297 (class 0 OID 0)
-- Dependencies: 255
-- Name: vet_conclusion_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.vet_conclusion_id_seq OWNED BY public.vet_conclusion.id;


--
-- TOC entry 230 (class 1259 OID 17667)
-- Name: vet_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.vet_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.vet_id_seq OWNER TO app_admin;

--
-- TOC entry 5299 (class 0 OID 0)
-- Dependencies: 230
-- Name: vet_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.vet_id_seq OWNED BY public.vet.id;


--
-- TOC entry 234 (class 1259 OID 17708)
-- Name: vet_specialization; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.vet_specialization (
    vet_id integer NOT NULL,
    specialization_id integer NOT NULL
);


ALTER TABLE public.vet_specialization OWNER TO app_admin;

--
-- TOC entry 238 (class 1259 OID 17754)
-- Name: visit; Type: TABLE; Schema: public; Owner: app_admin
--

CREATE TABLE public.visit (
    id integer NOT NULL,
    appointment_id integer,
    pet_id integer NOT NULL,
    vet_id integer NOT NULL,
    visit_datetime timestamp without time zone NOT NULL,
    complaints text,
    diagnosis_id integer
);


ALTER TABLE public.visit OWNER TO app_admin;

--
-- TOC entry 237 (class 1259 OID 17753)
-- Name: visit_id_seq; Type: SEQUENCE; Schema: public; Owner: app_admin
--

CREATE SEQUENCE public.visit_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.visit_id_seq OWNER TO app_admin;

--
-- TOC entry 5303 (class 0 OID 0)
-- Dependencies: 237
-- Name: visit_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: app_admin
--

ALTER SEQUENCE public.visit_id_seq OWNED BY public.visit.id;


--
-- TOC entry 4901 (class 2604 OID 17730)
-- Name: appointment id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.appointment ALTER COLUMN id SET DEFAULT nextval('public.appointment_id_seq'::regclass);


--
-- TOC entry 4917 (class 2604 OID 18530)
-- Name: backup_log id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.backup_log ALTER COLUMN id SET DEFAULT nextval('public.backup_log_id_seq'::regclass);


--
-- TOC entry 4908 (class 2604 OID 18199)
-- Name: breed id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.breed ALTER COLUMN id SET DEFAULT nextval('public.breed_id_seq'::regclass);


--
-- TOC entry 4909 (class 2604 OID 18216)
-- Name: diagnosis id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.diagnosis ALTER COLUMN id SET DEFAULT nextval('public.diagnosis_id_seq'::regclass);


--
-- TOC entry 4919 (class 2604 OID 18584)
-- Name: import_log id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.import_log ALTER COLUMN id SET DEFAULT nextval('public.import_log_id_seq'::regclass);


--
-- TOC entry 4910 (class 2604 OID 18350)
-- Name: medicine id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.medicine ALTER COLUMN id SET DEFAULT nextval('public.medicine_id_seq'::regclass);


--
-- TOC entry 4896 (class 2604 OID 17643)
-- Name: owner id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.owner ALTER COLUMN id SET DEFAULT nextval('public.owner_id_seq'::regclass);


--
-- TOC entry 4900 (class 2604 OID 17692)
-- Name: pet id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.pet ALTER COLUMN id SET DEFAULT nextval('public.pet_id_seq'::regclass);


--
-- TOC entry 4914 (class 2604 OID 18384)
-- Name: receipt id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.receipt ALTER COLUMN id SET DEFAULT nextval('public.receipt_id_seq'::regclass);


--
-- TOC entry 4916 (class 2604 OID 18419)
-- Name: receipt_item id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.receipt_item ALTER COLUMN id SET DEFAULT nextval('public.receipt_item_id_seq'::regclass);


--
-- TOC entry 4904 (class 2604 OID 17825)
-- Name: role id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.role ALTER COLUMN id SET DEFAULT nextval('public.role_id_seq'::regclass);


--
-- TOC entry 4912 (class 2604 OID 18369)
-- Name: service id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.service ALTER COLUMN id SET DEFAULT nextval('public.service_id_seq'::regclass);


--
-- TOC entry 4897 (class 2604 OID 17660)
-- Name: specialization id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.specialization ALTER COLUMN id SET DEFAULT nextval('public.specialization_id_seq'::regclass);


--
-- TOC entry 4907 (class 2604 OID 18188)
-- Name: species id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.species ALTER COLUMN id SET DEFAULT nextval('public.species_id_seq'::regclass);


--
-- TOC entry 4905 (class 2604 OID 17836)
-- Name: users id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.users ALTER COLUMN id SET DEFAULT nextval('public.users_id_seq'::regclass);


--
-- TOC entry 4898 (class 2604 OID 17671)
-- Name: vet id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.vet ALTER COLUMN id SET DEFAULT nextval('public.vet_id_seq'::regclass);


--
-- TOC entry 4915 (class 2604 OID 18400)
-- Name: vet_conclusion id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.vet_conclusion ALTER COLUMN id SET DEFAULT nextval('public.vet_conclusion_id_seq'::regclass);


--
-- TOC entry 4903 (class 2604 OID 17757)
-- Name: visit id; Type: DEFAULT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.visit ALTER COLUMN id SET DEFAULT nextval('public.visit_id_seq'::regclass);


--
-- TOC entry 4940 (class 2606 OID 16687)
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- TOC entry 4968 (class 2606 OID 17739)
-- Name: appointment appointment_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.appointment
    ADD CONSTRAINT appointment_pkey PRIMARY KEY (id);


--
-- TOC entry 5026 (class 2606 OID 18540)
-- Name: backup_log backup_log_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.backup_log
    ADD CONSTRAINT backup_log_pkey PRIMARY KEY (id);


--
-- TOC entry 4994 (class 2606 OID 18204)
-- Name: breed breed_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.breed
    ADD CONSTRAINT breed_pkey PRIMARY KEY (id);


--
-- TOC entry 4998 (class 2606 OID 18222)
-- Name: diagnosis diagnosis_name_key; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.diagnosis
    ADD CONSTRAINT diagnosis_name_key UNIQUE (name);


--
-- TOC entry 5000 (class 2606 OID 18220)
-- Name: diagnosis diagnosis_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.diagnosis
    ADD CONSTRAINT diagnosis_pkey PRIMARY KEY (id);


--
-- TOC entry 5029 (class 2606 OID 18600)
-- Name: import_log import_log_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.import_log
    ADD CONSTRAINT import_log_pkey PRIMARY KEY (id);


--
-- TOC entry 5004 (class 2606 OID 18363)
-- Name: medicine medicine_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.medicine
    ADD CONSTRAINT medicine_pkey PRIMARY KEY (id);


--
-- TOC entry 4942 (class 2606 OID 17653)
-- Name: owner owner_email_key; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.owner
    ADD CONSTRAINT owner_email_key UNIQUE (email);


--
-- TOC entry 4944 (class 2606 OID 17655)
-- Name: owner owner_phone_key; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.owner
    ADD CONSTRAINT owner_phone_key UNIQUE (phone);


--
-- TOC entry 4946 (class 2606 OID 17651)
-- Name: owner owner_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.owner
    ADD CONSTRAINT owner_pkey PRIMARY KEY (id);


--
-- TOC entry 4963 (class 2606 OID 17701)
-- Name: pet pet_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.pet
    ADD CONSTRAINT pet_pkey PRIMARY KEY (id);


--
-- TOC entry 5024 (class 2606 OID 18428)
-- Name: receipt_item receipt_item_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.receipt_item
    ADD CONSTRAINT receipt_item_pkey PRIMARY KEY (id);


--
-- TOC entry 5013 (class 2606 OID 18388)
-- Name: receipt receipt_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.receipt
    ADD CONSTRAINT receipt_pkey PRIMARY KEY (id);


--
-- TOC entry 5015 (class 2606 OID 18390)
-- Name: receipt receipt_visit_id_key; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.receipt
    ADD CONSTRAINT receipt_visit_id_key UNIQUE (visit_id);


--
-- TOC entry 4981 (class 2606 OID 17831)
-- Name: role role_name_key; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.role
    ADD CONSTRAINT role_name_key UNIQUE (name);


--
-- TOC entry 4983 (class 2606 OID 17829)
-- Name: role role_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.role
    ADD CONSTRAINT role_pkey PRIMARY KEY (id);


--
-- TOC entry 5009 (class 2606 OID 18378)
-- Name: service service_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.service
    ADD CONSTRAINT service_pkey PRIMARY KEY (id);


--
-- TOC entry 4948 (class 2606 OID 17666)
-- Name: specialization specialization_name_key; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.specialization
    ADD CONSTRAINT specialization_name_key UNIQUE (name);


--
-- TOC entry 4950 (class 2606 OID 17664)
-- Name: specialization specialization_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.specialization
    ADD CONSTRAINT specialization_pkey PRIMARY KEY (id);


--
-- TOC entry 4990 (class 2606 OID 18194)
-- Name: species species_name_key; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.species
    ADD CONSTRAINT species_name_key UNIQUE (name);


--
-- TOC entry 4992 (class 2606 OID 18192)
-- Name: species species_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.species
    ADD CONSTRAINT species_pkey PRIMARY KEY (id);


--
-- TOC entry 4996 (class 2606 OID 18206)
-- Name: breed uq_breed_species_name; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.breed
    ADD CONSTRAINT uq_breed_species_name UNIQUE (species_id, name);


--
-- TOC entry 5006 (class 2606 OID 18507)
-- Name: medicine uq_medicine_name_form_manufacturer; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.medicine
    ADD CONSTRAINT uq_medicine_name_form_manufacturer UNIQUE (name, form, manufacturer);


--
-- TOC entry 5011 (class 2606 OID 18509)
-- Name: service uq_service_name; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.service
    ADD CONSTRAINT uq_service_name UNIQUE (name);


--
-- TOC entry 4952 (class 2606 OID 17861)
-- Name: vet uq_vet_user_id; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.vet
    ADD CONSTRAINT uq_vet_user_id UNIQUE (user_id);


--
-- TOC entry 4986 (class 2606 OID 17846)
-- Name: users users_login_key; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_login_key UNIQUE (login);


--
-- TOC entry 4988 (class 2606 OID 17844)
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- TOC entry 5017 (class 2606 OID 18407)
-- Name: vet_conclusion vet_conclusion_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.vet_conclusion
    ADD CONSTRAINT vet_conclusion_pkey PRIMARY KEY (id);


--
-- TOC entry 5019 (class 2606 OID 18409)
-- Name: vet_conclusion vet_conclusion_visit_id_key; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.vet_conclusion
    ADD CONSTRAINT vet_conclusion_visit_id_key UNIQUE (visit_id);


--
-- TOC entry 4954 (class 2606 OID 17685)
-- Name: vet vet_email_key; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.vet
    ADD CONSTRAINT vet_email_key UNIQUE (email);


--
-- TOC entry 4956 (class 2606 OID 17687)
-- Name: vet vet_phone_key; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.vet
    ADD CONSTRAINT vet_phone_key UNIQUE (phone);


--
-- TOC entry 4958 (class 2606 OID 17683)
-- Name: vet vet_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.vet
    ADD CONSTRAINT vet_pkey PRIMARY KEY (id);


--
-- TOC entry 4966 (class 2606 OID 17714)
-- Name: vet_specialization vet_specialization_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.vet_specialization
    ADD CONSTRAINT vet_specialization_pkey PRIMARY KEY (vet_id, specialization_id);


--
-- TOC entry 4977 (class 2606 OID 17767)
-- Name: visit visit_appointment_id_key; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.visit
    ADD CONSTRAINT visit_appointment_id_key UNIQUE (appointment_id);


--
-- TOC entry 4979 (class 2606 OID 17765)
-- Name: visit visit_pkey; Type: CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.visit
    ADD CONSTRAINT visit_pkey PRIMARY KEY (id);


--
-- TOC entry 4969 (class 1259 OID 17750)
-- Name: ix_appointment_pet_id; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_appointment_pet_id ON public.appointment USING btree (pet_id);


--
-- TOC entry 4970 (class 1259 OID 17751)
-- Name: ix_appointment_scheduled_at; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_appointment_scheduled_at ON public.appointment USING btree (scheduled_at);


--
-- TOC entry 4971 (class 1259 OID 17752)
-- Name: ix_appointment_vet_id; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_appointment_vet_id ON public.appointment USING btree (vet_id);


--
-- TOC entry 5027 (class 1259 OID 18541)
-- Name: ix_backup_log_status; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_backup_log_status ON public.backup_log USING btree (status);


--
-- TOC entry 5030 (class 1259 OID 18601)
-- Name: ix_import_log_status; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_import_log_status ON public.import_log USING btree (status);


--
-- TOC entry 5001 (class 1259 OID 18364)
-- Name: ix_medicine_name; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_medicine_name ON public.medicine USING btree (name);


--
-- TOC entry 5002 (class 1259 OID 18614)
-- Name: ix_medicine_search_vector; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_medicine_search_vector ON public.medicine USING gin (search_vector);


--
-- TOC entry 4959 (class 1259 OID 18240)
-- Name: ix_pet_breed_id; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_pet_breed_id ON public.pet USING btree (breed_id);


--
-- TOC entry 4960 (class 1259 OID 17707)
-- Name: ix_pet_owner_id; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_pet_owner_id ON public.pet USING btree (owner_id);


--
-- TOC entry 4961 (class 1259 OID 18239)
-- Name: ix_pet_species_id; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_pet_species_id ON public.pet USING btree (species_id);


--
-- TOC entry 5020 (class 1259 OID 18444)
-- Name: ix_receipt_item_medicine_id; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_receipt_item_medicine_id ON public.receipt_item USING btree (medicine_id);


--
-- TOC entry 5021 (class 1259 OID 18445)
-- Name: ix_receipt_item_receipt_id; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_receipt_item_receipt_id ON public.receipt_item USING btree (receipt_id);


--
-- TOC entry 5022 (class 1259 OID 18446)
-- Name: ix_receipt_item_service_id; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_receipt_item_service_id ON public.receipt_item USING btree (service_id);


--
-- TOC entry 5007 (class 1259 OID 18379)
-- Name: ix_service_name; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_service_name ON public.service USING btree (name);


--
-- TOC entry 4984 (class 1259 OID 17852)
-- Name: ix_users_role_id; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_users_role_id ON public.users USING btree (role_id);


--
-- TOC entry 4964 (class 1259 OID 17725)
-- Name: ix_vet_specialization_specialization_id; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_vet_specialization_specialization_id ON public.vet_specialization USING btree (specialization_id);


--
-- TOC entry 4972 (class 1259 OID 18241)
-- Name: ix_visit_diagnosis_id; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_visit_diagnosis_id ON public.visit USING btree (diagnosis_id);


--
-- TOC entry 4973 (class 1259 OID 17783)
-- Name: ix_visit_pet_id; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_visit_pet_id ON public.visit USING btree (pet_id);


--
-- TOC entry 4974 (class 1259 OID 17784)
-- Name: ix_visit_vet_id; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_visit_vet_id ON public.visit USING btree (vet_id);


--
-- TOC entry 4975 (class 1259 OID 17785)
-- Name: ix_visit_visit_datetime; Type: INDEX; Schema: public; Owner: app_admin
--

CREATE INDEX ix_visit_visit_datetime ON public.visit USING btree (visit_datetime);


--
-- TOC entry 5050 (class 2620 OID 18611)
-- Name: medicine trg_medicine_search_vector_insert; Type: TRIGGER; Schema: public; Owner: app_admin
--

CREATE TRIGGER trg_medicine_search_vector_insert BEFORE INSERT ON public.medicine FOR EACH ROW EXECUTE FUNCTION public.medicine_search_vector_update();


--
-- TOC entry 5051 (class 2620 OID 18612)
-- Name: medicine trg_medicine_search_vector_update; Type: TRIGGER; Schema: public; Owner: app_admin
--

CREATE TRIGGER trg_medicine_search_vector_update BEFORE UPDATE OF name, form, manufacturer ON public.medicine FOR EACH ROW EXECUTE FUNCTION public.medicine_search_vector_update();


--
-- TOC entry 5037 (class 2606 OID 17740)
-- Name: appointment appointment_pet_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.appointment
    ADD CONSTRAINT appointment_pet_id_fkey FOREIGN KEY (pet_id) REFERENCES public.pet(id) ON DELETE RESTRICT;


--
-- TOC entry 5038 (class 2606 OID 17745)
-- Name: appointment appointment_vet_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.appointment
    ADD CONSTRAINT appointment_vet_id_fkey FOREIGN KEY (vet_id) REFERENCES public.vet(id) ON DELETE RESTRICT;


--
-- TOC entry 5044 (class 2606 OID 18207)
-- Name: breed breed_species_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.breed
    ADD CONSTRAINT breed_species_id_fkey FOREIGN KEY (species_id) REFERENCES public.species(id) ON DELETE RESTRICT;


--
-- TOC entry 5032 (class 2606 OID 18229)
-- Name: pet fk_pet_breed; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.pet
    ADD CONSTRAINT fk_pet_breed FOREIGN KEY (breed_id) REFERENCES public.breed(id) ON DELETE RESTRICT;


--
-- TOC entry 5033 (class 2606 OID 18224)
-- Name: pet fk_pet_species; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.pet
    ADD CONSTRAINT fk_pet_species FOREIGN KEY (species_id) REFERENCES public.species(id) ON DELETE RESTRICT;


--
-- TOC entry 5031 (class 2606 OID 17862)
-- Name: vet fk_vet_user_id_users; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.vet
    ADD CONSTRAINT fk_vet_user_id_users FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- TOC entry 5039 (class 2606 OID 18234)
-- Name: visit fk_visit_diagnosis; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.visit
    ADD CONSTRAINT fk_visit_diagnosis FOREIGN KEY (diagnosis_id) REFERENCES public.diagnosis(id) ON DELETE RESTRICT;


--
-- TOC entry 5034 (class 2606 OID 17702)
-- Name: pet pet_owner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.pet
    ADD CONSTRAINT pet_owner_id_fkey FOREIGN KEY (owner_id) REFERENCES public.owner(id) ON DELETE RESTRICT;


--
-- TOC entry 5047 (class 2606 OID 18429)
-- Name: receipt_item receipt_item_medicine_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.receipt_item
    ADD CONSTRAINT receipt_item_medicine_id_fkey FOREIGN KEY (medicine_id) REFERENCES public.medicine(id) ON DELETE RESTRICT;


--
-- TOC entry 5048 (class 2606 OID 18434)
-- Name: receipt_item receipt_item_receipt_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.receipt_item
    ADD CONSTRAINT receipt_item_receipt_id_fkey FOREIGN KEY (receipt_id) REFERENCES public.receipt(id) ON DELETE CASCADE;


--
-- TOC entry 5049 (class 2606 OID 18439)
-- Name: receipt_item receipt_item_service_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.receipt_item
    ADD CONSTRAINT receipt_item_service_id_fkey FOREIGN KEY (service_id) REFERENCES public.service(id) ON DELETE RESTRICT;


--
-- TOC entry 5045 (class 2606 OID 18391)
-- Name: receipt receipt_visit_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.receipt
    ADD CONSTRAINT receipt_visit_id_fkey FOREIGN KEY (visit_id) REFERENCES public.visit(id) ON DELETE RESTRICT;


--
-- TOC entry 5043 (class 2606 OID 17847)
-- Name: users users_role_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_role_id_fkey FOREIGN KEY (role_id) REFERENCES public.role(id) ON DELETE RESTRICT;


--
-- TOC entry 5046 (class 2606 OID 18410)
-- Name: vet_conclusion vet_conclusion_visit_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.vet_conclusion
    ADD CONSTRAINT vet_conclusion_visit_id_fkey FOREIGN KEY (visit_id) REFERENCES public.visit(id) ON DELETE CASCADE;


--
-- TOC entry 5035 (class 2606 OID 17715)
-- Name: vet_specialization vet_specialization_specialization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.vet_specialization
    ADD CONSTRAINT vet_specialization_specialization_id_fkey FOREIGN KEY (specialization_id) REFERENCES public.specialization(id) ON DELETE CASCADE;


--
-- TOC entry 5036 (class 2606 OID 17720)
-- Name: vet_specialization vet_specialization_vet_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.vet_specialization
    ADD CONSTRAINT vet_specialization_vet_id_fkey FOREIGN KEY (vet_id) REFERENCES public.vet(id) ON DELETE CASCADE;


--
-- TOC entry 5040 (class 2606 OID 17768)
-- Name: visit visit_appointment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.visit
    ADD CONSTRAINT visit_appointment_id_fkey FOREIGN KEY (appointment_id) REFERENCES public.appointment(id) ON DELETE RESTRICT;


--
-- TOC entry 5041 (class 2606 OID 17773)
-- Name: visit visit_pet_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.visit
    ADD CONSTRAINT visit_pet_id_fkey FOREIGN KEY (pet_id) REFERENCES public.pet(id) ON DELETE RESTRICT;


--
-- TOC entry 5042 (class 2606 OID 17778)
-- Name: visit visit_vet_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: app_admin
--

ALTER TABLE ONLY public.visit
    ADD CONSTRAINT visit_vet_id_fkey FOREIGN KEY (vet_id) REFERENCES public.vet(id) ON DELETE RESTRICT;


--
-- TOC entry 5248 (class 0 OID 0)
-- Dependencies: 5
-- Name: SCHEMA public; Type: ACL; Schema: -; Owner: pg_database_owner
--

GRANT USAGE ON SCHEMA public TO app_user;
GRANT USAGE ON SCHEMA public TO app_readonly;
GRANT ALL ON SCHEMA public TO app_admin;


--
-- TOC entry 5249 (class 0 OID 0)
-- Dependencies: 225
-- Name: TABLE alembic_version; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.alembic_version TO app_user;
GRANT SELECT ON TABLE public.alembic_version TO app_readonly;


--
-- TOC entry 5250 (class 0 OID 0)
-- Dependencies: 236
-- Name: TABLE appointment; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.appointment TO app_user;
GRANT SELECT ON TABLE public.appointment TO app_readonly;


--
-- TOC entry 5252 (class 0 OID 0)
-- Dependencies: 235
-- Name: SEQUENCE appointment_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.appointment_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.appointment_id_seq TO app_readonly;


--
-- TOC entry 5253 (class 0 OID 0)
-- Dependencies: 260
-- Name: TABLE backup_log; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.backup_log TO app_user;
GRANT SELECT ON TABLE public.backup_log TO app_readonly;


--
-- TOC entry 5255 (class 0 OID 0)
-- Dependencies: 259
-- Name: SEQUENCE backup_log_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.backup_log_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.backup_log_id_seq TO app_readonly;


--
-- TOC entry 5256 (class 0 OID 0)
-- Dependencies: 246
-- Name: TABLE breed; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.breed TO app_user;
GRANT SELECT ON TABLE public.breed TO app_readonly;


--
-- TOC entry 5258 (class 0 OID 0)
-- Dependencies: 245
-- Name: SEQUENCE breed_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.breed_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.breed_id_seq TO app_readonly;


--
-- TOC entry 5259 (class 0 OID 0)
-- Dependencies: 248
-- Name: TABLE diagnosis; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.diagnosis TO app_user;
GRANT SELECT ON TABLE public.diagnosis TO app_readonly;


--
-- TOC entry 5261 (class 0 OID 0)
-- Dependencies: 247
-- Name: SEQUENCE diagnosis_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.diagnosis_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.diagnosis_id_seq TO app_readonly;


--
-- TOC entry 5262 (class 0 OID 0)
-- Dependencies: 262
-- Name: TABLE import_log; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.import_log TO app_user;
GRANT SELECT ON TABLE public.import_log TO app_readonly;


--
-- TOC entry 5264 (class 0 OID 0)
-- Dependencies: 261
-- Name: SEQUENCE import_log_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.import_log_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.import_log_id_seq TO app_readonly;


--
-- TOC entry 5265 (class 0 OID 0)
-- Dependencies: 250
-- Name: TABLE medicine; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.medicine TO app_user;
GRANT SELECT ON TABLE public.medicine TO app_readonly;


--
-- TOC entry 5267 (class 0 OID 0)
-- Dependencies: 249
-- Name: SEQUENCE medicine_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.medicine_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.medicine_id_seq TO app_readonly;


--
-- TOC entry 5268 (class 0 OID 0)
-- Dependencies: 227
-- Name: TABLE owner; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.owner TO app_user;
GRANT SELECT ON TABLE public.owner TO app_readonly;


--
-- TOC entry 5270 (class 0 OID 0)
-- Dependencies: 226
-- Name: SEQUENCE owner_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.owner_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.owner_id_seq TO app_readonly;


--
-- TOC entry 5271 (class 0 OID 0)
-- Dependencies: 233
-- Name: TABLE pet; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.pet TO app_user;
GRANT SELECT ON TABLE public.pet TO app_readonly;


--
-- TOC entry 5273 (class 0 OID 0)
-- Dependencies: 232
-- Name: SEQUENCE pet_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.pet_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.pet_id_seq TO app_readonly;


--
-- TOC entry 5274 (class 0 OID 0)
-- Dependencies: 254
-- Name: TABLE receipt; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.receipt TO app_user;
GRANT SELECT ON TABLE public.receipt TO app_readonly;


--
-- TOC entry 5276 (class 0 OID 0)
-- Dependencies: 253
-- Name: SEQUENCE receipt_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.receipt_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.receipt_id_seq TO app_readonly;


--
-- TOC entry 5277 (class 0 OID 0)
-- Dependencies: 258
-- Name: TABLE receipt_item; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.receipt_item TO app_user;
GRANT SELECT ON TABLE public.receipt_item TO app_readonly;


--
-- TOC entry 5279 (class 0 OID 0)
-- Dependencies: 257
-- Name: SEQUENCE receipt_item_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.receipt_item_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.receipt_item_id_seq TO app_readonly;


--
-- TOC entry 5280 (class 0 OID 0)
-- Dependencies: 240
-- Name: TABLE role; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.role TO app_user;
GRANT SELECT ON TABLE public.role TO app_readonly;


--
-- TOC entry 5282 (class 0 OID 0)
-- Dependencies: 239
-- Name: SEQUENCE role_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.role_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.role_id_seq TO app_readonly;


--
-- TOC entry 5283 (class 0 OID 0)
-- Dependencies: 252
-- Name: TABLE service; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.service TO app_user;
GRANT SELECT ON TABLE public.service TO app_readonly;


--
-- TOC entry 5285 (class 0 OID 0)
-- Dependencies: 251
-- Name: SEQUENCE service_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.service_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.service_id_seq TO app_readonly;


--
-- TOC entry 5286 (class 0 OID 0)
-- Dependencies: 229
-- Name: TABLE specialization; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.specialization TO app_user;
GRANT SELECT ON TABLE public.specialization TO app_readonly;


--
-- TOC entry 5288 (class 0 OID 0)
-- Dependencies: 228
-- Name: SEQUENCE specialization_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.specialization_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.specialization_id_seq TO app_readonly;


--
-- TOC entry 5289 (class 0 OID 0)
-- Dependencies: 244
-- Name: TABLE species; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.species TO app_user;
GRANT SELECT ON TABLE public.species TO app_readonly;


--
-- TOC entry 5291 (class 0 OID 0)
-- Dependencies: 243
-- Name: SEQUENCE species_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.species_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.species_id_seq TO app_readonly;


--
-- TOC entry 5292 (class 0 OID 0)
-- Dependencies: 242
-- Name: TABLE users; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.users TO app_user;
GRANT SELECT ON TABLE public.users TO app_readonly;


--
-- TOC entry 5294 (class 0 OID 0)
-- Dependencies: 241
-- Name: SEQUENCE users_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.users_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.users_id_seq TO app_readonly;


--
-- TOC entry 5295 (class 0 OID 0)
-- Dependencies: 231
-- Name: TABLE vet; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.vet TO app_user;
GRANT SELECT ON TABLE public.vet TO app_readonly;


--
-- TOC entry 5296 (class 0 OID 0)
-- Dependencies: 256
-- Name: TABLE vet_conclusion; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.vet_conclusion TO app_user;
GRANT SELECT ON TABLE public.vet_conclusion TO app_readonly;


--
-- TOC entry 5298 (class 0 OID 0)
-- Dependencies: 255
-- Name: SEQUENCE vet_conclusion_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.vet_conclusion_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.vet_conclusion_id_seq TO app_readonly;


--
-- TOC entry 5300 (class 0 OID 0)
-- Dependencies: 230
-- Name: SEQUENCE vet_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.vet_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.vet_id_seq TO app_readonly;


--
-- TOC entry 5301 (class 0 OID 0)
-- Dependencies: 234
-- Name: TABLE vet_specialization; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.vet_specialization TO app_user;
GRANT SELECT ON TABLE public.vet_specialization TO app_readonly;


--
-- TOC entry 5302 (class 0 OID 0)
-- Dependencies: 238
-- Name: TABLE visit; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.visit TO app_user;
GRANT SELECT ON TABLE public.visit TO app_readonly;


--
-- TOC entry 5304 (class 0 OID 0)
-- Dependencies: 237
-- Name: SEQUENCE visit_id_seq; Type: ACL; Schema: public; Owner: app_admin
--

GRANT SELECT,USAGE ON SEQUENCE public.visit_id_seq TO app_user;
GRANT SELECT ON SEQUENCE public.visit_id_seq TO app_readonly;


--
-- TOC entry 2183 (class 826 OID 17635)
-- Name: DEFAULT PRIVILEGES FOR SEQUENCES; Type: DEFAULT ACL; Schema: public; Owner: app_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE app_admin IN SCHEMA public GRANT SELECT,USAGE ON SEQUENCES TO app_user;
ALTER DEFAULT PRIVILEGES FOR ROLE app_admin IN SCHEMA public GRANT SELECT ON SEQUENCES TO app_readonly;


--
-- TOC entry 2182 (class 826 OID 17634)
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: public; Owner: app_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE app_admin IN SCHEMA public GRANT SELECT,INSERT,DELETE,UPDATE ON TABLES TO app_user;
ALTER DEFAULT PRIVILEGES FOR ROLE app_admin IN SCHEMA public GRANT SELECT ON TABLES TO app_readonly;


-- Completed on 2026-12-29 18:28:40

--
-- PostgreSQL database dump complete
--

\unrestrict TH3xw7PSiXxRyT02IGz58lT2xWeHflAu298TuYoWQpmEn7Uv2imrSsvhSCv5R6A

