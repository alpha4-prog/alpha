--
-- PostgreSQL database dump
--

-- Dumped from database version 16.2
-- Dumped by pg_dump version 16.2

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: applications; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.applications (
    id integer NOT NULL,
    application_ref character varying(32) NOT NULL,
    user_id integer NOT NULL,
    asset_id integer NOT NULL,
    down_payment_pct numeric(5,2) NOT NULL,
    term_months integer NOT NULL,
    frequency character varying(10) NOT NULL,
    cash_price integer NOT NULL,
    down_payment integer NOT NULL,
    financed_amount integer NOT NULL,
    markup_pct numeric(5,2) NOT NULL,
    markup_amount integer NOT NULL,
    total_payable integer NOT NULL,
    installment_count integer NOT NULL,
    installment_amount integer NOT NULL,
    last_installment_amount integer NOT NULL,
    monthly_equivalent integer NOT NULL,
    momo_avg_monthly_inflow integer NOT NULL,
    momo_low_month_inflow integer NOT NULL,
    momo_avg_monthly_outflow integer NOT NULL,
    momo_avg_transactions integer NOT NULL,
    momo_statement_months integer NOT NULL,
    score integer NOT NULL,
    risk_band character varying(20) NOT NULL,
    score_factors json NOT NULL,
    recommendation character varying(20) NOT NULL,
    affordability_ratio numeric(6,4) NOT NULL,
    status character varying(20) NOT NULL,
    decision_note text,
    decided_by_user_id integer,
    decided_at timestamp with time zone,
    id_document_path character varying(300),
    momo_statement_path character varying(300),
    created_at timestamp with time zone NOT NULL
);


--
-- Name: applications_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.applications_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: applications_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.applications_id_seq OWNED BY public.applications.id;


--
-- Name: assets; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.assets (
    id integer NOT NULL,
    distributor_id integer NOT NULL,
    name character varying(160) NOT NULL,
    slug character varying(160) NOT NULL,
    category character varying(40) NOT NULL,
    tagline character varying(200) NOT NULL,
    description text NOT NULL,
    cash_price integer NOT NULL,
    markup_6m numeric(5,2) NOT NULL,
    markup_9m numeric(5,2) NOT NULL,
    markup_12m numeric(5,2) NOT NULL,
    default_term_months integer NOT NULL,
    terms json NOT NULL,
    min_down_pct numeric(5,2) NOT NULL,
    max_down_pct numeric(5,2) NOT NULL,
    default_down_pct numeric(5,2) NOT NULL,
    units_in_stock integer NOT NULL,
    is_digital boolean NOT NULL,
    mdm_enabled boolean NOT NULL,
    image_url character varying(300) NOT NULL,
    income_use character varying(220) NOT NULL,
    income_lift_rwf integer NOT NULL,
    featured boolean NOT NULL,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: assets_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.assets_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: assets_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.assets_id_seq OWNED BY public.assets.id;


--
-- Name: contracts; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.contracts (
    id integer NOT NULL,
    contract_ref character varying(32) NOT NULL,
    application_id integer NOT NULL,
    user_id integer NOT NULL,
    asset_id integer NOT NULL,
    principal integer NOT NULL,
    down_payment integer NOT NULL,
    markup_pct numeric(5,2) NOT NULL,
    markup_amount integer NOT NULL,
    total_payable integer NOT NULL,
    installment_count integer NOT NULL,
    installment_amount integer NOT NULL,
    last_installment_amount integer NOT NULL,
    frequency character varying(10) NOT NULL,
    term_months integer NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL,
    next_due_date date,
    amount_paid integer NOT NULL,
    installments_paid integer NOT NULL,
    status character varying(20) NOT NULL,
    lock_status character varying(20) NOT NULL,
    device_identifier character varying(80),
    locked_at timestamp with time zone,
    completed_at timestamp with time zone,
    overdue_days integer NOT NULL,
    last_payment_at timestamp with time zone,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: contracts_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.contracts_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: contracts_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.contracts_id_seq OWNED BY public.contracts.id;


--
-- Name: distributors; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.distributors (
    id integer NOT NULL,
    name character varying(160) NOT NULL,
    contact_name character varying(120) NOT NULL,
    phone character varying(20) NOT NULL,
    email character varying(160),
    location character varying(120) NOT NULL,
    commission_pct numeric(5,2) NOT NULL,
    agreement_signed_on date,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: distributors_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.distributors_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: distributors_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.distributors_id_seq OWNED BY public.distributors.id;


--
-- Name: guarantors; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.guarantors (
    id integer NOT NULL,
    application_id integer NOT NULL,
    full_name character varying(120) NOT NULL,
    phone character varying(20) NOT NULL,
    relationship_to_applicant character varying(80) NOT NULL,
    consented boolean NOT NULL,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: guarantors_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.guarantors_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: guarantors_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.guarantors_id_seq OWNED BY public.guarantors.id;


--
-- Name: installments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.installments (
    id integer NOT NULL,
    contract_id integer NOT NULL,
    sequence integer NOT NULL,
    due_date date NOT NULL,
    amount integer NOT NULL,
    amount_paid integer NOT NULL,
    status character varying(16) NOT NULL,
    paid_at timestamp with time zone
);


--
-- Name: installments_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.installments_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: installments_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.installments_id_seq OWNED BY public.installments.id;


--
-- Name: lockout_events; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.lockout_events (
    id integer NOT NULL,
    contract_id integer NOT NULL,
    action character varying(10) NOT NULL,
    source character varying(20) NOT NULL,
    reason text,
    success boolean NOT NULL,
    provider_ref character varying(120),
    actor_user_id integer,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: lockout_events_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.lockout_events_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: lockout_events_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.lockout_events_id_seq OWNED BY public.lockout_events.id;


--
-- Name: message_logs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.message_logs (
    id integer NOT NULL,
    customer_id integer,
    contract_id integer,
    installment_id integer,
    channel character varying(20) NOT NULL,
    template character varying(40) NOT NULL,
    to_phone character varying(20) NOT NULL,
    body text NOT NULL,
    status character varying(20) NOT NULL,
    provider_ref character varying(120),
    dedupe_key character varying(160),
    sent_for_date date,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: message_logs_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.message_logs_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: message_logs_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.message_logs_id_seq OWNED BY public.message_logs.id;


--
-- Name: payment_allocations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.payment_allocations (
    id integer NOT NULL,
    payment_id integer NOT NULL,
    installment_id integer NOT NULL,
    amount integer NOT NULL
);


--
-- Name: payment_allocations_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.payment_allocations_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: payment_allocations_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.payment_allocations_id_seq OWNED BY public.payment_allocations.id;


--
-- Name: payments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.payments (
    id integer NOT NULL,
    payment_ref character varying(40) NOT NULL,
    contract_id integer NOT NULL,
    customer_id integer NOT NULL,
    amount integer NOT NULL,
    currency character varying(3) NOT NULL,
    phone character varying(20) NOT NULL,
    provider character varying(20) NOT NULL,
    provider_ref character varying(120),
    status character varying(16) NOT NULL,
    simulated boolean NOT NULL,
    failure_reason text,
    raw_response json,
    initiated_at timestamp with time zone NOT NULL,
    completed_at timestamp with time zone
);


--
-- Name: payments_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.payments_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: payments_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.payments_id_seq OWNED BY public.payments.id;


--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    id integer NOT NULL,
    role character varying(16) NOT NULL,
    full_name character varying(120) NOT NULL,
    phone character varying(20),
    email character varying(160),
    national_id character varying(16),
    occupation character varying(120),
    business_location character varying(120),
    monthly_income integer,
    pin_hash character varying(255),
    password_hash character varying(255),
    created_at timestamp with time zone NOT NULL
);


--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.users_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: users_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.users_id_seq OWNED BY public.users.id;


--
-- Name: applications id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.applications ALTER COLUMN id SET DEFAULT nextval('public.applications_id_seq'::regclass);


--
-- Name: assets id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.assets ALTER COLUMN id SET DEFAULT nextval('public.assets_id_seq'::regclass);


--
-- Name: contracts id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contracts ALTER COLUMN id SET DEFAULT nextval('public.contracts_id_seq'::regclass);


--
-- Name: distributors id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.distributors ALTER COLUMN id SET DEFAULT nextval('public.distributors_id_seq'::regclass);


--
-- Name: guarantors id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.guarantors ALTER COLUMN id SET DEFAULT nextval('public.guarantors_id_seq'::regclass);


--
-- Name: installments id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.installments ALTER COLUMN id SET DEFAULT nextval('public.installments_id_seq'::regclass);


--
-- Name: lockout_events id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lockout_events ALTER COLUMN id SET DEFAULT nextval('public.lockout_events_id_seq'::regclass);


--
-- Name: message_logs id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.message_logs ALTER COLUMN id SET DEFAULT nextval('public.message_logs_id_seq'::regclass);


--
-- Name: payment_allocations id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payment_allocations ALTER COLUMN id SET DEFAULT nextval('public.payment_allocations_id_seq'::regclass);


--
-- Name: payments id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payments ALTER COLUMN id SET DEFAULT nextval('public.payments_id_seq'::regclass);


--
-- Name: users id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users ALTER COLUMN id SET DEFAULT nextval('public.users_id_seq'::regclass);


--
-- Name: applications applications_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.applications
    ADD CONSTRAINT applications_pkey PRIMARY KEY (id);


--
-- Name: assets assets_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.assets
    ADD CONSTRAINT assets_pkey PRIMARY KEY (id);


--
-- Name: contracts contracts_application_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contracts
    ADD CONSTRAINT contracts_application_id_key UNIQUE (application_id);


--
-- Name: contracts contracts_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contracts
    ADD CONSTRAINT contracts_pkey PRIMARY KEY (id);


--
-- Name: distributors distributors_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.distributors
    ADD CONSTRAINT distributors_name_key UNIQUE (name);


--
-- Name: distributors distributors_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.distributors
    ADD CONSTRAINT distributors_pkey PRIMARY KEY (id);


--
-- Name: guarantors guarantors_application_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.guarantors
    ADD CONSTRAINT guarantors_application_id_key UNIQUE (application_id);


--
-- Name: guarantors guarantors_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.guarantors
    ADD CONSTRAINT guarantors_pkey PRIMARY KEY (id);


--
-- Name: installments installments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.installments
    ADD CONSTRAINT installments_pkey PRIMARY KEY (id);


--
-- Name: lockout_events lockout_events_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lockout_events
    ADD CONSTRAINT lockout_events_pkey PRIMARY KEY (id);


--
-- Name: message_logs message_logs_dedupe_key_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.message_logs
    ADD CONSTRAINT message_logs_dedupe_key_key UNIQUE (dedupe_key);


--
-- Name: message_logs message_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.message_logs
    ADD CONSTRAINT message_logs_pkey PRIMARY KEY (id);


--
-- Name: payment_allocations payment_allocations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payment_allocations
    ADD CONSTRAINT payment_allocations_pkey PRIMARY KEY (id);


--
-- Name: payments payments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payments
    ADD CONSTRAINT payments_pkey PRIMARY KEY (id);


--
-- Name: payment_allocations uq_allocation_payment_installment; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payment_allocations
    ADD CONSTRAINT uq_allocation_payment_installment UNIQUE (payment_id, installment_id);


--
-- Name: installments uq_installment_contract_sequence; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.installments
    ADD CONSTRAINT uq_installment_contract_sequence UNIQUE (contract_id, sequence);


--
-- Name: users users_national_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_national_id_key UNIQUE (national_id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: ix_applications_application_ref; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_applications_application_ref ON public.applications USING btree (application_ref);


--
-- Name: ix_applications_asset_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_applications_asset_id ON public.applications USING btree (asset_id);


--
-- Name: ix_applications_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_applications_created_at ON public.applications USING btree (created_at);


--
-- Name: ix_applications_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_applications_status ON public.applications USING btree (status);


--
-- Name: ix_applications_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_applications_user_id ON public.applications USING btree (user_id);


--
-- Name: ix_assets_category; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_assets_category ON public.assets USING btree (category);


--
-- Name: ix_assets_distributor_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_assets_distributor_id ON public.assets USING btree (distributor_id);


--
-- Name: ix_assets_slug; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_assets_slug ON public.assets USING btree (slug);


--
-- Name: ix_contracts_asset_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_contracts_asset_id ON public.contracts USING btree (asset_id);


--
-- Name: ix_contracts_contract_ref; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_contracts_contract_ref ON public.contracts USING btree (contract_ref);


--
-- Name: ix_contracts_next_due_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_contracts_next_due_date ON public.contracts USING btree (next_due_date);


--
-- Name: ix_contracts_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_contracts_status ON public.contracts USING btree (status);


--
-- Name: ix_contracts_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_contracts_user_id ON public.contracts USING btree (user_id);


--
-- Name: ix_installments_contract_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_installments_contract_id ON public.installments USING btree (contract_id);


--
-- Name: ix_installments_due_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_installments_due_date ON public.installments USING btree (due_date);


--
-- Name: ix_installments_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_installments_status ON public.installments USING btree (status);


--
-- Name: ix_lockout_events_contract_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_lockout_events_contract_id ON public.lockout_events USING btree (contract_id);


--
-- Name: ix_message_logs_contract_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_message_logs_contract_id ON public.message_logs USING btree (contract_id);


--
-- Name: ix_message_logs_customer_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_message_logs_customer_id ON public.message_logs USING btree (customer_id);


--
-- Name: ix_payment_allocations_installment_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_payment_allocations_installment_id ON public.payment_allocations USING btree (installment_id);


--
-- Name: ix_payment_allocations_payment_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_payment_allocations_payment_id ON public.payment_allocations USING btree (payment_id);


--
-- Name: ix_payments_contract_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_payments_contract_id ON public.payments USING btree (contract_id);


--
-- Name: ix_payments_customer_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_payments_customer_id ON public.payments USING btree (customer_id);


--
-- Name: ix_payments_payment_ref; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_payments_payment_ref ON public.payments USING btree (payment_ref);


--
-- Name: ix_payments_provider_ref; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_payments_provider_ref ON public.payments USING btree (provider_ref);


--
-- Name: ix_payments_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_payments_status ON public.payments USING btree (status);


--
-- Name: ix_users_email; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email);


--
-- Name: ix_users_phone; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_users_phone ON public.users USING btree (phone);


--
-- Name: ix_users_role; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_users_role ON public.users USING btree (role);


--
-- Name: applications applications_asset_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.applications
    ADD CONSTRAINT applications_asset_id_fkey FOREIGN KEY (asset_id) REFERENCES public.assets(id);


--
-- Name: applications applications_decided_by_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.applications
    ADD CONSTRAINT applications_decided_by_user_id_fkey FOREIGN KEY (decided_by_user_id) REFERENCES public.users(id);


--
-- Name: applications applications_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.applications
    ADD CONSTRAINT applications_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- Name: assets assets_distributor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.assets
    ADD CONSTRAINT assets_distributor_id_fkey FOREIGN KEY (distributor_id) REFERENCES public.distributors(id);


--
-- Name: contracts contracts_application_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contracts
    ADD CONSTRAINT contracts_application_id_fkey FOREIGN KEY (application_id) REFERENCES public.applications(id);


--
-- Name: contracts contracts_asset_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contracts
    ADD CONSTRAINT contracts_asset_id_fkey FOREIGN KEY (asset_id) REFERENCES public.assets(id);


--
-- Name: contracts contracts_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contracts
    ADD CONSTRAINT contracts_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- Name: guarantors guarantors_application_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.guarantors
    ADD CONSTRAINT guarantors_application_id_fkey FOREIGN KEY (application_id) REFERENCES public.applications(id);


--
-- Name: installments installments_contract_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.installments
    ADD CONSTRAINT installments_contract_id_fkey FOREIGN KEY (contract_id) REFERENCES public.contracts(id);


--
-- Name: lockout_events lockout_events_actor_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lockout_events
    ADD CONSTRAINT lockout_events_actor_user_id_fkey FOREIGN KEY (actor_user_id) REFERENCES public.users(id);


--
-- Name: lockout_events lockout_events_contract_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lockout_events
    ADD CONSTRAINT lockout_events_contract_id_fkey FOREIGN KEY (contract_id) REFERENCES public.contracts(id);


--
-- Name: message_logs message_logs_contract_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.message_logs
    ADD CONSTRAINT message_logs_contract_id_fkey FOREIGN KEY (contract_id) REFERENCES public.contracts(id);


--
-- Name: message_logs message_logs_customer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.message_logs
    ADD CONSTRAINT message_logs_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES public.users(id);


--
-- Name: message_logs message_logs_installment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.message_logs
    ADD CONSTRAINT message_logs_installment_id_fkey FOREIGN KEY (installment_id) REFERENCES public.installments(id);


--
-- Name: payment_allocations payment_allocations_installment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payment_allocations
    ADD CONSTRAINT payment_allocations_installment_id_fkey FOREIGN KEY (installment_id) REFERENCES public.installments(id);


--
-- Name: payment_allocations payment_allocations_payment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payment_allocations
    ADD CONSTRAINT payment_allocations_payment_id_fkey FOREIGN KEY (payment_id) REFERENCES public.payments(id);


--
-- Name: payments payments_contract_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payments
    ADD CONSTRAINT payments_contract_id_fkey FOREIGN KEY (contract_id) REFERENCES public.contracts(id);


--
-- Name: payments payments_customer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payments
    ADD CONSTRAINT payments_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES public.users(id);


--
-- PostgreSQL database dump complete
--

