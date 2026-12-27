# Tim — Personal Blog (Project 3, Web Development)

A small, complete Django blog for **Tim**, built for Project 3 (Python Programming).
Anyone can read every post; signed-in authors can publish new posts (with an optional
cover image) and edit or delete only the posts they own — the server enforces that rule.
Visitors can apply for an account from the sign-in page, and a superuser reviews every
request and can delete any author's post (editing stays with the author). The site owner
also gets a **Users** page: browse every account, open all posts by one person, delete an
account (with its posts), and tidy up old application records from the **Review** page.

The site uses the supplied logo (`logo/xxbs_img1.png`, School of Artificial Intelligence,
Shenzhen University) as the header mark and favicon. The homepage is laid out as a warm
paper "student's notebook": serif greeting, a botanical sprig, and a two-column grid of
illustrated post cards. The grid stays two columns down to 760 px and stacks on phones;
article pages use a 720 px reading column with balanced headings and a clear owner bar.
The complete Django project sits at the repository root: `manage.py`, `Blog/` (settings),
`blogs/` (the app), `evidence/`, `scripts/` and `requirements.txt`.

---

## Features

| Requirement | How it is met |
| --- | --- |
| Introduce the author on the homepage | Intro: "A student's notebook" kicker, "Hi, I'm Tim.", one-line summary and a sprig illustration |
| List all posts by date, public | `/` shows every post newest-first as a card grid: cover image, date, tag chip, title, excerpt, "Read the post" link and author |
| About page | `/about/` explains who writes here, what the two course projects are and how accounts, images, editing and deleting work |
| Read the full post | `/posts/<pk>/` shows title, author, date and full text; readable without signing in |
| Two accounts, two posts | `seed_demo` creates `tim` (superuser/author) and `kai`, and adds two posts through the admin add form — both written from Tim's own projects (NumPy image encoder, Matplotlib iris charts) |
| Model `BlogPost` | `title`, `text`, `image` (optional upload), `date_added` (auto), `owner` (FK to `AUTH_USER_MODEL`) |
| Separate new / edit forms | `PostForm` (`title`, `text`, `image` — image optional, max 5 MB, JPG/PNG/WebP/GIF) used by `new_post` and `edit_post` |
| Cover image on posts | Uploaded image replaces the default illustration on the homepage card (3:2 crop) and is shown at its own proportions on the article page; can be replaced or cleared when editing; deleting a post removes its file |
| Apply for an account (visitors) | `/accounts/apply/` — public form (username, optional email, password twice, optional note); stored as a pending `AccountApplication`, no account yet |
| Superuser receives and decides | Header shows a **Review** link with a pending-count badge for superusers; `/accounts/applications/` lists pending requests with **Approve & create account** / **Decline** (POST only) |
| Approval creates the account | Approving makes the `User` with the password the applicant chose (stored hashed, never plaintext), so they can sign in right away; declining creates nothing |
| Permission check before processing the form | `edit_post` raises `PermissionDenied` (403) unless `can_edit_post(user, post)` — the author only; `delete_post` uses `can_delete_post` — the author or a superuser |
| Superuser powers | A superuser sees **Delete** on every post (card and article), gets a distinct "Superuser mode" bar on someone else's article offering Delete only, and can delete any author's post. Editing always belongs to the author |
| Delete application records | Each record on `/accounts/applications/` (waiting or recently decided) has a delete link to a confirmation page; POST removes only the record, never an account it may have created |
| User management | Header **Users** link → `/accounts/users/` lists every account with role, email, joined date and post count, plus a username/email search; superusers only |
| Browse a user's posts | **View posts** opens `/accounts/users/<pk>/posts/`: that person's posts newest-first, each with Read / Delete shortcuts (Edit only appears on the superuser's own posts); empty state when they have none |
| Delete users | **Delete** opens a confirmation page listing the posts that will go with the account; POST deletes the user, their posts and uploaded image files. Self-deletion is refused so the site cannot lock itself out; review records survive with `decided_by` cleared |
| Delete a post | `delete_post` asks for confirmation first, then removes the row (and its uploaded image) and returns to `/` with a flash message |
| Prominent author controls | Filled "+ New post" button in the header and under the homepage intro; `Edit post` / `Delete` buttons on manageable cards and at the top of the article page |
| Login / logout | Django `django.contrib.auth.urls` + custom templates (`/accounts/login/`, etc.) |

## Tech stack

- Python 3.13 / 3.14 (tested on Python 3.14)
- Django 6.1.4 (tested); `requirements.txt` accepts Django 5.2 LTS and newer
- SQLite (default database)
- Plain Django templates + one hand-written CSS file, no front-end framework or CDN
- Fraunces (headlines) and Inter (UI text) bundled locally as WOFF2 in `static/blogs/fonts/`

## Project structure

```
personal-blog/                  # repository root (rename to your repository name)
├── manage.py
├── requirements.txt
├── README.md
├── Blog/                       # project settings package
│   ├── settings.py
│   ├── urls.py                 # admin/, accounts/, include("blogs.urls")
│   ├── asgi.py
│   └── wsgi.py
├── blogs/                      # the app
│   ├── models.py               # BlogPost (+ image), AccountApplication (approve/reject)
│   ├── forms.py                # PostForm (title, text, image), ApplicationForm, CoverImageInput
│   ├── views.py                # home, about, detail, new/edit/delete, apply, applications, decide, delete_application, manage_users, user_posts, delete_user
│   ├── context_processors.py   # pending-applications badge for superusers
│   ├── urls.py                 # app routes (app_name = "blogs")
│   ├── admin.py                # BlogPost + read-only AccountApplication
│   ├── tests.py                # 90 automated tests
│   ├── migrations/
│   ├── management/commands/
│   │   └── seed_demo.py        # creates demo accounts + 2 posts via /admin/
│   ├── templates/
│   │   ├── 403.html
│   │   ├── 404.html
│   │   ├── registration/login.html
│   │   └── blogs/
│   │       ├── base.html       # shared header, nav, footer
│   │       ├── home.html       # intro + card grid of all posts
│   │       ├── about.html      # about this notebook
│   │       ├── detail.html     # one full post
│   │       ├── new_post.html   # publish form (with optional cover upload)
│   │       ├── edit_post.html  # edit form (preview, replace or clear the image)
│   │       ├── delete_post.html # delete confirmation
│   │       ├── apply.html      # visitor account application
│   │       ├── apply_done.html # "application sent" confirmation
│   │       ├── applications.html # superuser review inbox (approve, decline, delete record)
│   │       ├── delete_application.html # confirmation for removing a review record
│   │       ├── manage_users.html # superuser people directory with search
│   │       ├── user_posts.html # one person's posts with read / edit / delete
│   │       ├── delete_user.html # confirmation listing the posts that will be deleted
│   │       └── widgets/clearable_file_input.html
│   └── static/blogs/
│       ├── css/style.css
│       ├── fonts/              # Fraunces + Inter WOFF2
│       └── img/                # logo.png, cover-iris.png, cover-encoder.svg, cover-notebook.svg
├── scripts/make_covers.py      # rebuilds the three card covers from the course projects
├── scripts/capture_evidence.py # optional: regenerates report screenshots
├── media/                      # uploaded cover images (git-ignored, created on demand)
└── evidence/                   # screenshots from the running site
```

## Run locally

Commands below use `python`; on Windows `py` works the same way if `python` is not on PATH.

```bash
# 1. Open a terminal in the repository root (the folder containing manage.py)

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Windows cmd:
# .venv\Scripts\activate.bat
# macOS / Linux:
# source .venv/bin/activate

# 3. Install dependencies
python -m pip install -r requirements.txt

# 4. Create the SQLite database
python manage.py migrate

# 5. Create the demo accounts and the two starter posts
python manage.py seed_demo

# 6. Start the development server
python manage.py runserver
```

Open **http://127.0.0.1:8000/** in a browser. Stop the server with `Ctrl+C`.

### Demo accounts (local classroom use only)

| Username | Password | Role |
| --- | --- | --- |
| `tim` | `tim-blog-2026` | Author and Django superuser (`/admin/`) |
| `kai` | `kai-blog-2026` | Second signed-in account for the access-rule demo |

Passwords are stored only as Django password hashes. They are published here because
this is a local teaching demo, not a production site.

To try the new flows, open the site in a second browser (or sign out):

- **Apply for an account:** click **Apply** in the header (or the link on the sign-in
  page), pick a username and password and send the request. The database currently holds
  one pending demo request from `mira` (password `orchid-71-cloud`); approving it lets
  her sign in with that password.
- **Review:** sign in as `tim` and look for **Review** with an orange count badge in the
  header, then open `/accounts/applications/` to approve or decline.
- **Cover image:** sign in as any author, click **+ New post** and attach a picture in the
  "Cover image (optional)" field; editing the post shows the current image with a
  **Clear** checkbox and a file field to replace it.
- **Superuser powers:** as `tim`, cards and articles for other authors' posts show
  **Delete** only (with a "Superuser mode" bar on the article); opening `/posts/<pk>/edit/`
  for someone else's post returns 403. His own posts keep Edit and Delete.
- **Review records:** on **Review**, every pending card has **Delete record** and each row
  under "Recently decided" has **Delete**; both open a confirmation page. Deleting an
  approved record leaves the account in place.
- **Users:** as `tim`, click **Users** in the header to search accounts, click **View posts**
  on any person to browse their posts (Read / Delete, plus Edit on `tim`'s own), or click
  **Delete** to remove that account and its posts. `tim`'s own row says "Current account"
  instead of Delete.

### Without `seed_demo` (manual admin workflow)

`seed_demo` does exactly what a person would do by hand: it signs in as `tim` and POSTs
the two posts to `/admin/blogs/blogpost/add/`. To do it manually instead:

```bash
python manage.py createsuperuser        # create "tim"
python manage.py runserver
```

Then create `kai` and the two posts at <http://127.0.0.1:8000/admin/>.
`seed_demo` is idempotent: if the users or posts already exist it changes nothing.

## Pages and routes

| Action | Path | Who can use it | View |
| --- | --- | --- | --- |
| Browse posts | `/` | Anyone | `blogs.views.home` |
| About the blog | `/about/` | Anyone | `blogs.views.about` |
| Read a post | `/posts/<pk>/` | Anyone | `blogs.views.detail` |
| Publish a post | `/posts/new/` | Signed-in user | `blogs.views.new_post` |
| Edit a post | `/posts/<pk>/edit/` | Author of that post only | `blogs.views.edit_post` |
| Delete a post | `/posts/<pk>/delete/` | Author of that post or a superuser | `blogs.views.delete_post` |
| Apply for an account | `/accounts/apply/` | Anyone (guests) | `blogs.views.apply_account` |
| Application sent | `/accounts/apply/sent/` | The applicant, once | `blogs.views.application_sent` |
| Review applications | `/accounts/applications/` | Superuser only | `blogs.views.applications` |
| Approve / decline (POST) | `/accounts/applications/<pk>/decide/` | Superuser only | `blogs.views.decide_application` |
| Delete an application record | `/accounts/applications/<pk>/delete/` | Superuser only | `blogs.views.delete_application` |
| Manage users (search with `?q=`) | `/accounts/users/` | Superuser only | `blogs.views.manage_users` |
| Browse a user's posts | `/accounts/users/<pk>/posts/` | Superuser only | `blogs.views.user_posts` |
| Delete a user | `/accounts/users/<pk>/delete/` | Superuser only, never their own account | `blogs.views.delete_user` |
| Sign in | `/accounts/login/` | Anyone | Django `LoginView` |
| Sign out (POST) | `/accounts/logout/` | Signed-in user | Django `LogoutView` |
| Admin site | `/admin/` | Staff user (`tim`) | Django admin |

`BlogPost` keeps `title`, `text`, an optional `image`, `date_added` and `owner`. When no
image is uploaded, the card's tag chip, cover image and excerpt are derived in
`blogs/models.py`: keyword rules map an iris/matplotlib post to the iris chart cover, a
NumPy/encoder post to the patch-to-token diagram, and anything else to the neutral notebook
illustration. An uploaded image always wins (`post.cover_url`, `post.cover_alt_text`).

### Account applications

`AccountApplication` stores `username`, optional `email`, optional `message`, the
applicant's **hashed** password, `status` (`pending` / `approved` / `rejected`),
`created_at`, `decided_at` and `decided_by`. The model owns the two decisions:

- `approve(reviewer)` creates the `User` with the stored hash and marks the request
  approved. If the username was taken in the meantime it raises `ValueError`, the view
  shows an error and the request stays pending — no crash, no duplicate user.
- `reject(reviewer)` only marks the request declined; no account is created.

The apply form validates the username against existing users and pending requests, runs
Django's password validators and confirms both password fields. Only superusers can open
`/accounts/applications/` or POST a decision (`superuser_required`: guests go to login,
signed-in non-superusers get `403`); decisions are POST-only (`require_POST`).

### Deleting review records

`/accounts/applications/<pk>/delete/` (shown as **Delete record** on pending cards
and **Delete** on decided rows) uses the same superuser check. `GET` shows a confirmation
page that names the applicant and explains the consequence; only `POST` removes the
`AccountApplication` row. An approved record is history only: the `User` it created (and
their posts) is not touched. To remove an account, use **Users**.

### User management (`/accounts/users/`)

The superuser-only **Users** page annotates every account with its post count
(`Count("blog_posts")`), orders superusers first, and accepts an optional `?q=` search over
username and email. Each row links to:

- **View posts** — `/accounts/users/<pk>/posts/` lists only that person's posts (newest
  first) with the same Read / Delete links used elsewhere (Edit only on the superuser's
  own posts); an empty state explains when they have published nothing.
- **Delete** — `/accounts/users/<pk>/delete/` shows a confirmation page listing the
  account and every post that goes with it. On `POST` the view deletes each uploaded post
  image file, then deletes the user; the existing `owner` foreign key (`CASCADE`) removes
  the posts, and `AccountApplication.decided_by` (`SET_NULL`) keeps review history with the
  reviewer cleared. The account you are signed in with never shows Delete, and attempting
  its URL redirects back with an error, so a superuser cannot lock themselves out.

All three views are protected by `@superuser_required`: guests are redirected to login and
signed-in non-superusers receive `403`.

### Cover images

`scripts/make_covers.py` regenerates the three covers in `blogs/static/blogs/img/`.
All three are 1200 × 800 (3:2), matching the card and article cover frames:

- `cover-iris.png` — Project 2's logistic-regression regions laid out as a 3:2 chart
  with small editorial captions, refitted with the same 105/45 stratified split,
  scaler and model (`random_state=42`).
- `cover-encoder.svg` — Project 1's pipeline (one image → 49 patches → 50 tokens → 512
  numbers), labelled with the real first ten values from `output_tokens.npz`.
- `cover-notebook.svg` — fallback illustration for posts written from the web form.

```bash
python -m pip install matplotlib scikit-learn
python scripts/make_covers.py
```

### Access rules

| Visitor | Signed in? | Owns the post? | `GET /posts/<pk>/edit/` | `POST /posts/<pk>/edit/` |
| --- | --- | --- | --- | --- |
| Guest | No | – | `302` → `/accounts/login/?next=…` | `302` → login, nothing saved |
| `tim` | Yes (superuser) | Yes | `200` edit form filled with current values | `302` → `/posts/<pk>/`, same row updated |
| Superuser | Yes (superuser) | No | `403` "Only the author can edit this post." | `403`, nothing saved |
| `kai` / other user | Yes | No | `403` "Only the author can edit this post." | `403`, original row unchanged |

`@login_required` handles guests. Inside `edit_post` and `delete_post` the permission check
runs **before** the form is created (or the post is touched):

```python
def can_edit_post(user, post):
    return user.is_authenticated and user == post.owner

def can_delete_post(user, post):
    return user.is_authenticated and (user == post.owner or user.is_superuser)

post = get_object_or_404(BlogPost, pk=pk)
if not can_edit_post(request.user, post):
    raise PermissionDenied("Only the author can edit this post.")
```

`new_post` never takes an owner from the request body; it sets `post.owner = request.user`
after `form.save(commit=False)`. `PostForm.Meta.fields` is only `["title", "text", "image"]`,
so `owner`, `pk` and `date_added` cannot be submitted or tampered with through the form.
`edit_post` is author-only and keeps the same row and owner; when the image is replaced or
cleared it deletes the old file from storage, and `delete_post` removes the uploaded file
with the post.

`delete_post` uses the same `@login_required` + owner check. `GET` only shows a confirmation
page; the row is removed only on `POST`:

| Visitor | `GET /posts/<pk>/delete/` | `POST /posts/<pk>/delete/` |
| --- | --- | --- |
| Guest | `302` → login | `302` → login, post kept |
| Author | `200` confirmation with the post title and excerpt | `302` → `/`, post deleted, success message |
| Superuser (another author's post) | `200` confirmation noting superuser mode | `302` → `/`, post deleted, success message |
| Other signed-in user | `403` branded page | `403`, post kept |

## Tests

```bash
python manage.py test blogs
```

90 tests cover: homepage/detail/about public access and ordering (including the "learning
Python" intro), automatic tag and cover selection, 404 for missing posts, guest redirects
for new/edit/delete (GET and POST), owner publishing with the correct owner, owner editing
the same row (count stays the same, pk and owner unchanged), owner deleting a post after
confirmation, empty-title validation, 403 for a signed-in non-owner on edit and delete
(GET and POST, post unchanged), who sees the Edit / Delete / New post buttons, and the
login / logout flow. The functional extensions add tests for: optional image upload
(default cover fallback, image shown on card and article, keep / replace / clear on edit,
old file removed, non-image rejected, file removed on delete); visitor applications
(public form, pending row with hashed password and no user, duplicate / existing username,
password mismatch and weak password, confirmation page shown once); superuser review
(guest redirect, non-superuser 403 on page and decision, badge count, approve creates an
account that can sign in, cannot decide twice, decline creates nothing, taken username
fails cleanly, unknown action, GET rejected with 405); superuser post powers (sees Delete
but not Edit on someone else's post, can delete another author's post, cannot edit it
(GET and POST return 403, post unchanged), can still edit their own post, owner keeps the
plain view, other regular users still get 403); review-record deletion (delete links for
pending and decided records, guest redirect, regular user 403, GET confirms without
deleting, POST removes the record, approved account survives record deletion, missing
record 404); and user management (Users nav link only for superusers, guest redirect and
member 403 on every user page, directory lists roles / emails / post counts and hides
Delete for self, search by username and email with an empty state, per-user posts page
shows only that author's posts with Read / Delete links — Edit only for the superuser's
own posts — and handles empty or missing users, delete confirmation lists posts, POST
removes user + posts + uploaded images, deleting a user without posts, review records
survive with `decided_by` cleared, self-deletion blocked, 404 for a missing user). All
90 pass.

## Evidence screenshots

`evidence/` contains current-theme screenshots taken from the running server
(`http://127.0.0.1:8000`) on 26 December 2026:

| File | Shows |
| --- | --- |
| `01_home_guest.png` | Public homepage: introduction, two dated project posts newest-first, guest nav |
| `02_article_guest.png` | Guest reading a full post (title, byline, cover, body; no edit controls) |
| `03_apply_form.png` / `04_apply_sent.png` | Visitor account application form and one-shot confirmation |
| `05_review_pending.png` | Superuser **Review** inbox with a pending request and header badge |
| `06_new_post_form.png` | New-post form with title, text and optional cover upload |
| `07_edit_form.png` | Edit form: pre-filled fields, current image preview, **Clear** / replace controls |
| `08_edit_saved.png` | Saved edit: flash message, new title, same post #17, uploaded cover |
| `09_edit_forbidden.png` | `kai` opening `tim`'s edit URL receives the branded 403 page |
| `10_superuser_delete_only.png` | Superuser on another author's post: "Superuser mode" bar with **Delete post** only |
| `11_superuser_edit_forbidden.png` | Superuser edit URL for that post also returns 403 |
| `12_users.png` | **Users** directory: roles, post counts, search, Delete hidden for self |
| `13_user_posts_mira.png` | One author's posts with **Read** / **Delete** (no **Edit**) |
| `14_home_mobile.png` | Responsive homepage at 390 px (single-column card grid) |

The screenshots were captured with Playwright driving locally installed Chrome; the temporary
test account and post used for the walkthrough were removed afterwards, leaving the demo
database at two accounts (`tim`, `kai`) and two posts.

## PDF report

The 8-page PDF report is submitted to the course separately and is not stored in this
repository. It follows the SZU experiment-report template and keeps its original layout:
the cover page, the five English section titles (Objectives, Overview, Implementations,
Results, Discussion) and the grading page. The body is written in Chinese, with English
kept only where necessary (code identifiers, URLs, UI labels and screenshot text); the
cover fields are filled in Chinese with the student ID left blank. The report is
black-and-white except red highlights for key rules and test results: black table headers
without shading, plain rules, figure captions centered, table captions above their tables,
framed figures and a black code box; the overall architecture diagram in Overview and the
role/capability matrix in Discussion use soft colours to separate layers and roles.
Overview opens directly with Figure 1 (under the heading, followed by the explanatory
paragraph and Table 1), and Figure 2 closes the section before Implementations starts. The
account and review extensions form a separate subsection under Implementations with a
regular centered figure. Discussion uses a normal centered role matrix styled with a pale
slate header and booktabs-like rules so it blends with the report typography, followed by
two subsections of concise bullet points plus a short limitations paragraph and closing
takeaway; the editing screenshots in Figure 6 sit side by side with a narrow gap and even
margins. Its figures combine the current-theme UI screenshots with the architecture,
request-lifecycle and entity-relationship diagrams. There is no References section. The
evidence screenshots used in the report are in `evidence/`, and the editable XeLaTeX
source stays with the separate submission material rather than in this repository.

## Notes and limitations

- `DEBUG = True` and the fallback `SECRET_KEY` in `settings.py` are for local development
  only. For a real deployment set `DJANGO_DEBUG=False`, export `DJANGO_SECRET_KEY`, set
  `ALLOWED_HOSTS`, run `collectstatic` and use a production database.
- `TIME_ZONE = "Asia/Shanghai"` and `USE_TZ = True`; dates are stored in UTC and shown in
  the local time zone of the server settings.
- Publishing is limited to accounts that exist in the database. New accounts are created
  either in the admin, by `seed_demo`, or by a superuser approving an application on
  `/accounts/applications/`; there is no instant self-registration, by design.
- Uploaded images live in `media/posts/<year>/<month>/` (served by Django only while
  `DEBUG = True`). In production point the web server at `MEDIA_ROOT` and make sure that
  directory is writable and backed up.
