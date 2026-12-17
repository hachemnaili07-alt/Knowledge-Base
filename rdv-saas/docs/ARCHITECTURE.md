# Architecture & schéma de base de données — SaaS de réservation (v0, à valider)

> Nom de travail : **Créno** (modifiable). Sous-domaine public : `monsalon.creno.fr`.

## 1. Stack retenue

| Besoin | Choix | Pourquoi |
|---|---|---|
| Front + back | **Next.js 15 (App Router) + TypeScript** | Un seul projet pour l'espace pro, la page publique et l'API (Server Actions, Route Handlers) |
| UI | **Tailwind CSS + shadcn/ui** | Composants accessibles, gros boutons, rendu propre sur mobile |
| Base de données + auth | **Supabase (région UE : Francfort `eu-central-1`, ou Paris `eu-west-3`)** | Postgres complet, authentification par lien magique, Row Level Security (RLS) |
| Dates / fuseaux | **`date-fns` + `@date-fns/tz`** | Calcul des créneaux en heure locale `Europe/Paris`, gestion du changement d'heure |
| Validation | **Zod** | Mêmes règles côté formulaire et côté serveur |
| Emails | **Resend** (région UE) + **React Email** | Modèles d'email écrits en React |
| SMS | **Brevo** (recommandé plutôt que Twilio) | Entreprise française, données en UE, moins cher pour la France, expéditeur alphanumérique (« MonSalon ») |
| Paiements | **Stripe Billing** (abonnements) + **Stripe Connect Express** (acomptes) | Voir §5 : l'acompte doit arriver sur le compte du pro, pas sur le nôtre |
| Tâches planifiées | **Vercel Cron** (toutes les 5 min) → route `/api/cron/*` | Rappels, expiration des réservations non payées, liste d'attente |
| Hébergement | **Vercel, fonctions en région `cdg1` (Paris)** | Simple. Variante 100 % souveraine possible plus tard : Scaleway + Supabase auto-hébergé |
| Tests | **Vitest** (logique des créneaux) + **Playwright** (parcours de réservation) | |

Les écarts avec ta stack suggérée sont deux ajouts : **Stripe Connect** pour les acomptes, et **Brevo plutôt que Twilio**.

## 2. Architecture générale

```
                 ┌──────────────────────────── Next.js (Vercel, Paris) ───────────────────────────┐
 Client final ──▶│  /  (middleware : monsalon.creno.fr → /r/monsalon)                             │
                 │  /r/[slug]            page de réservation publique (sans compte)               │
                 │  /r/[slug]/gerer/[token]  annuler / déplacer                                   │
 Professionnel ─▶│  /app/*               espace pro (agenda, prestations, clients, réglages…)     │
                 │  /api/webhooks/stripe   /api/cron/*   /api/google/callback                    │
                 └───────┬────────────────────┬──────────────────┬───────────────┬────────────────┘
                         │                    │                  │               │
                  Supabase Postgres      Stripe (Billing    Resend / Brevo   Google Calendar API
                  (UE) + Auth + RLS       + Connect)         (email / SMS)
```

Principes :

- **Multi-tenant par `organization_id`** : chaque table métier porte l'identifiant du salon, et les politiques RLS limitent chaque pro à ses propres données.
- **La page publique ne touche jamais la base directement** : elle passe par des Server Actions qui utilisent la clé service côté serveur, valident tout avec Zod et n'exposent que le strict nécessaire (jamais les noms des autres clients).
- **Toutes les dates sont stockées en `timestamptz` (UTC)**. Les horaires d'ouverture sont stockés en **heure locale** (`time`) avec le fuseau du salon. Les créneaux sont calculés en heure locale puis convertis en UTC (voir §4).
- **Montants en centimes (`integer`)**, devise `EUR`.

### Organisation du code

```
rdv-saas/
  app/
    (public)/r/[slug]/…        réservation publique
    (pro)/app/…                espace pro
    api/…                      webhooks, cron, OAuth Google
  lib/
    availability/              calcul des créneaux (pur, testé unitairement)
    booking/                   création, annulation, déplacement
    notifications/             email, SMS, modèles
    billing/                   Stripe
  supabase/migrations/         SQL versionné
  emails/                      modèles React Email
```

## 3. Schéma de base de données

```sql
create extension if not exists btree_gist;   -- pour l'anti double-réservation
create extension if not exists citext;

-- ───────── Comptes & salons ─────────
create table organizations (
  id               uuid primary key default gen_random_uuid(),
  name             text not null,
  slug             citext not null unique,              -- "monsalon" → monsalon.creno.fr
  timezone         text not null default 'Europe/Paris',
  phone            text, address text, description text, logo_url text,
  -- règles de réservation
  min_notice_minutes     int  not null default 60,      -- délai minimum avant un RDV
  max_advance_days       int  not null default 60,      -- jusqu'à quand on peut réserver
  cancel_limit_hours     int  not null default 24,      -- "X heures avant"
  slot_step_minutes      int  not null default 15,      -- pas entre deux créneaux proposés
  -- acompte
  deposit_mode     text not null default 'none' check (deposit_mode in ('none','deposit','card_hold')),
  deposit_percent  int  check (deposit_percent between 1 and 100),
  stripe_connect_account_id text,
  -- abonnement
  plan             text not null default 'trial' check (plan in ('trial','solo','team')),
  subscription_status text not null default 'trialing', -- copie du statut Stripe
  trial_ends_at    timestamptz not null default now() + interval '14 days',
  stripe_customer_id text, stripe_subscription_id text,
  sms_monthly_quota int not null default 100,
  created_at       timestamptz not null default now()
);

-- Un utilisateur Supabase (auth.users) peut appartenir à un salon
create table memberships (
  organization_id uuid references organizations on delete cascade,
  user_id         uuid references auth.users on delete cascade,
  role            text not null check (role in ('owner','admin','staff')),
  primary key (organization_id, user_id)
);

-- Collaborateur = un agenda. Peut avoir ou non un login (user_id facultatif).
create table staff (
  id              uuid primary key default gen_random_uuid(),
  organization_id uuid not null references organizations on delete cascade,
  user_id         uuid references auth.users,
  display_name    text not null,
  color           text not null default '#6366f1',
  is_active       boolean not null default true,
  position        int not null default 0
);

-- ───────── Prestations ─────────
create table services (
  id               uuid primary key default gen_random_uuid(),
  organization_id  uuid not null references organizations on delete cascade,
  name             text not null,
  description      text,
  duration_minutes int  not null check (duration_minutes > 0),
  buffer_minutes   int  not null default 0,     -- temps de battement APRÈS la prestation
  price_cents      int  not null check (price_cents >= 0),
  is_active        boolean not null default true,
  position         int not null default 0
);

create table staff_services (                    -- qui sait faire quoi
  staff_id   uuid references staff on delete cascade,
  service_id uuid references services on delete cascade,
  primary key (staff_id, service_id)
);

-- ───────── Disponibilités ─────────
-- Horaires hebdomadaires, en heure locale. Plusieurs plages par jour = pauses.
-- staff_id NULL = horaires du salon ; sinon horaires propres au collaborateur.
create table working_hours (
  id              uuid primary key default gen_random_uuid(),
  organization_id uuid not null references organizations on delete cascade,
  staff_id        uuid references staff on delete cascade,
  weekday         smallint not null check (weekday between 1 and 7),  -- 1 = lundi (ISO)
  start_time      time not null,
  end_time        time not null check (end_time > start_time)
);

-- Congés, fermetures exceptionnelles, jours fériés (staff_id NULL = tout le salon)
create table time_off (
  id              uuid primary key default gen_random_uuid(),
  organization_id uuid not null references organizations on delete cascade,
  staff_id        uuid references staff on delete cascade,
  starts_at       timestamptz not null,
  ends_at         timestamptz not null check (ends_at > starts_at),
  reason          text,                       -- "Congés", "Férié : 14 juillet"…
  source          text not null default 'manual' check (source in ('manual','holiday','google'))
);
-- Les jours fériés français sont proposés en 1 clic (API publique calendrier.api.gouv.fr).

-- ───────── Clients ─────────
create table clients (
  id               uuid primary key default gen_random_uuid(),
  organization_id  uuid not null references organizations on delete cascade,
  first_name text not null, last_name text,
  phone            text,                       -- format E.164 (+33…)
  email            citext,
  private_notes    text,                       -- visibles par le pro uniquement
  marketing_consent boolean not null default false,
  consent_at       timestamptz,                -- preuve de consentement RGPD
  no_show_count    int not null default 0,
  stripe_customer_id text,                     -- sur le compte Connect du pro
  created_at       timestamptz not null default now(),
  anonymized_at    timestamptz                 -- droit à l'effacement
);
create unique index on clients (organization_id, phone) where phone is not null and anonymized_at is null;
create index on clients (organization_id, email);

-- ───────── Rendez-vous ─────────
create table appointments (
  id              uuid primary key default gen_random_uuid(),
  organization_id uuid not null references organizations on delete cascade,
  staff_id        uuid not null references staff,
  service_id      uuid not null references services,
  client_id       uuid not null references clients,
  starts_at       timestamptz not null,
  ends_at         timestamptz not null,        -- fin de la prestation
  blocked_until   timestamptz not null,        -- ends_at + temps de battement
  status          text not null default 'confirmed' check (status in
                  ('pending_payment','confirmed','cancelled','no_show','completed')),
  hold_expires_at timestamptz,                 -- pour pending_payment (≈ 10 min)
  price_cents     int not null,                -- figé au moment de la réservation
  source          text not null check (source in ('online','manual')),
  manage_token_hash text not null,             -- lien annuler/déplacer (on stocke le hash)
  cancelled_at    timestamptz, cancelled_by text check (cancelled_by in ('client','pro')),
  google_event_id text,
  created_at      timestamptz not null default now(),

  -- ★ Garantie anti double-réservation, appliquée par Postgres lui-même :
  -- deux RDV actifs d'un même collaborateur ne peuvent pas se chevaucher.
  constraint no_overlap exclude using gist (
    staff_id with =,
    tstzrange(starts_at, blocked_until, '[)') with &&
  ) where (status in ('pending_payment','confirmed'))
);
create index on appointments (organization_id, starts_at);

create table payments (
  id                uuid primary key default gen_random_uuid(),
  appointment_id    uuid not null references appointments on delete cascade,
  kind              text not null check (kind in ('deposit','card_hold','no_show_fee','refund')),
  amount_cents      int not null,
  stripe_payment_intent_id text, stripe_setup_intent_id text,
  status            text not null,
  created_at        timestamptz not null default now()
);

-- ───────── Notifications ─────────
create table notifications (
  id              uuid primary key default gen_random_uuid(),
  organization_id uuid not null references organizations on delete cascade,
  appointment_id  uuid references appointments on delete cascade,
  kind            text not null,   -- confirmation | reminder_24h | cancellation | waitlist_offer…
  channel         text not null check (channel in ('email','sms')),
  status          text not null default 'pending',   -- pending | sent | failed
  provider_id     text, error text,
  sms_segments    int,                               -- pour la facturation des SMS
  sent_at         timestamptz,
  unique (appointment_id, kind, channel)             -- jamais deux fois le même rappel
);

-- ───────── Liste d'attente ─────────
create table waitlist_entries (
  id              uuid primary key default gen_random_uuid(),
  organization_id uuid not null references organizations on delete cascade,
  client_id       uuid not null references clients on delete cascade,
  service_id      uuid not null references services,
  staff_id        uuid references staff,              -- NULL = peu importe
  window_start    timestamptz not null,               -- "entre le 3 et le 10 mars"
  window_end      timestamptz not null,
  status          text not null default 'waiting' check (status in ('waiting','offered','booked','expired')),
  offered_at      timestamptz
);

-- ───────── Intégrations & conformité ─────────
create table google_calendar_links (
  staff_id      uuid primary key references staff on delete cascade,
  calendar_id   text not null,
  refresh_token_encrypted text not null,      -- chiffré (pgsodium / clé applicative)
  sync_token    text, last_synced_at timestamptz
);

create table sms_usage (                        -- agrégat mensuel, rapporté à Stripe
  organization_id uuid references organizations on delete cascade,
  month           date,
  segments        int not null default 0,
  reported_overage int not null default 0,
  primary key (organization_id, month)
);

create table audit_log (                        -- export / suppression RGPD, actions sensibles
  id bigserial primary key,
  organization_id uuid, actor_user_id uuid,
  action text not null, target text, at timestamptz not null default now()
);
```

Les politiques RLS seront fournies avec les migrations : un pro ne voit que les lignes dont l'`organization_id` correspond à l'une de ses `memberships`.

## 4. Points délicats et solutions retenues

### Réservations simultanées (double réservation)
- La contrainte `EXCLUDE ... tstzrange && ...` fait que **Postgres refuse le deuxième `INSERT`**, même si deux clients cliquent à la même milliseconde. On n'a ni verrou applicatif à gérer, ni compromis.
- Côté application, l'erreur `23P01` est traduite par : « Ce créneau vient d'être réservé, voici les créneaux encore libres ».
- Quand on choisit « n'importe quel collaborateur », on essaie les collaborateurs disponibles un par un jusqu'à ce que l'insertion réussisse.

### Fuseaux horaires & changement d'heure
- Le calcul des créneaux d'une journée part de la **date locale** (ex. 30/03/2025), applique les plages `working_hours` (ex. 09:00–12:00) **dans le fuseau du salon**, puis convertit chaque créneau en UTC.
- Un RDV à 10 h reste donc à 10 h, que ce soit en heure d'hiver ou d'été. Les heures qui n'existent pas (02:00–03:00 au passage à l'heure d'été) sont ignorées.
- Des tests unitaires couvrent explicitement les week-ends de fin mars et de fin octobre.

### Paiement avant confirmation
- Quand un acompte est demandé, le RDV est créé en `pending_payment`, ce qui **bloque le créneau** pendant 10 minutes, puis on redirige vers Stripe Checkout.
- Le webhook Stripe le passe en `confirmed`. Une tâche planifiée libère les créneaux restés impayés.

### Rappels fiables
- Toutes les 5 minutes, une tâche cherche les RDV confirmés qui commencent dans les 24 h et n'ont pas encore de ligne `notifications(reminder_24h)`.
- La contrainte `unique` garantit qu'un rappel n'est **jamais envoyé deux fois**, même si deux exécutions se chevauchent.

### Lien d'annulation sans compte
- On génère un jeton aléatoire de 32 octets, envoyé dans l'email et le SMS. Seul son hash SHA-256 est stocké en base.
- Le lien n'est plus accepté au-delà de `cancel_limit_hours` : on affiche alors le téléphone du salon.

## 5. Paiements : pourquoi Stripe Connect

- **Abonnements (Solo, Équipe)** : Stripe Billing sur *notre* compte. Il y a 4 prix : Solo mensuel 19 €, Solo annuel 190 € (2 mois offerts), Équipe mensuel 39 €, Équipe annuel 390 €. Les **SMS hors quota** passent par un *Billing Meter* (facturation à l'usage). L'essai de 14 jours **sans carte** est géré chez nous (`trial_ends_at`) : l'abonnement Stripe n'est créé que lorsque le pro choisit une formule.
- **Acomptes** : l'argent appartient au pro. Pour éviter d'encaisser pour le compte de tiers (ce qui est réglementé), chaque pro connecte son compte via **Stripe Connect Express** (inscription guidée par Stripe, en quelques minutes).
- **Empreinte bancaire** : on enregistre la carte via un **SetupIntent** pour un usage ultérieur, puis on prélève les frais d'absence **uniquement si le pro marque le RDV « absent »**. Une pré-autorisation classique, elle, expire au bout de 7 jours, ce qui ne convient pas à un RDV pris 3 semaines à l'avance.

## 6. RGPD

- Données hébergées en UE : base Supabase en région UE, Resend en UE, Brevo (France). Contrat de sous-traitance (DPA) avec chaque fournisseur, et une page « Sous-traitants » listant chacun d'eux.
- Le formulaire public contient une case **non pré-cochée** pour les communications marketing. Les rappels de RDV relèvent de l'exécution du service et ne demandent pas de consentement.
- Fiche client : boutons **« Exporter (JSON/CSV) »** et **« Supprimer »**. La suppression **anonymise** la fiche (nom, téléphone et email effacés) mais conserve les RDV pour le chiffre d'affaires. Chaque action est tracée dans `audit_log`.
- Purge automatique des clients inactifs depuis 3 ans, avec un réglage par salon.

## 7. Plan de livraison

1. **MVP** : inscription du pro, prestations, horaires et congés, page publique, agenda jour/semaine/mois avec ajout manuel, fiche client, email de confirmation, lien annuler/déplacer.
2. Rappels email et SMS 24 h avant.
3. Acompte / empreinte bancaire (Stripe Connect).
4. Abonnements (Stripe Billing), essai, quota SMS.
5. Plusieurs collaborateurs et rôles (le schéma est déjà prêt ; il s'agit d'ajouter l'interface).
6. Tableau de bord et statistiques.
7. Synchronisation Google Agenda et liste d'attente.
