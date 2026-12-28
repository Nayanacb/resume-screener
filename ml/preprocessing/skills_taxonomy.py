"""Curated skill dictionary used for skill extraction and normalisation.

Each entry maps a *canonical* skill name to:
  - category: broad grouping shown in the UI (language, framework, database, ...)
  - family:   skills in the same family are treated as *partially* matching
              (e.g. PostgreSQL vs MySQL are both relational databases).
              ``None`` means the skill only matches itself / its aliases.
  - aliases:  alternative spellings that normalise to the canonical name.
              Aliases are matched case-insensitively on token boundaries.
  - cs_aliases: aliases that must be matched case-sensitively (ambiguous
              English words such as "Go" or "R").

Partial matches are only ever drawn from the same family, so unrelated skills
(e.g. Java vs JavaScript) are never treated as equivalent.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SkillDef:
    name: str
    category: str
    family: str | None = None
    aliases: tuple[str, ...] = ()
    cs_aliases: tuple[str, ...] = field(default=())


def _s(name, category, family=None, aliases=(), cs_aliases=()):
    return SkillDef(name, category, family, tuple(aliases), tuple(cs_aliases))


LANG = "Programming Language"
FW = "Framework / Library"
DB = "Database"
CLOUD = "Cloud & DevOps"
TOOL = "Tool"
ML = "Data Science & ML"
CONCEPT = "Concept / Practice"
SOFT = "Soft Skill"

SKILLS: list[SkillDef] = [
    # ---------------- Programming languages ----------------
    _s("Python", LANG, "scripting_lang", ["python3", "py"]),
    _s("Java", LANG, "jvm_lang", ["core java", "java 8", "java 11", "java 17"]),
    _s("JavaScript", LANG, "web_lang", ["js", "ecmascript", "es6", "vanilla js"]),
    _s("TypeScript", LANG, "web_lang", ["ts"]),
    _s("C", LANG, "systems_lang", ["c language", "c programming"], cs_aliases=["C"]),
    _s("C++", LANG, "systems_lang", ["cpp", "c plus plus"]),
    _s("C#", LANG, "dotnet_lang", ["c sharp", "csharp"]),
    _s("Go", LANG, "systems_lang", ["golang", "go lang"], cs_aliases=["Go"]),
    _s("Rust", LANG, "systems_lang"),
    _s("Kotlin", LANG, "jvm_lang"),
    _s("Scala", LANG, "jvm_lang"),
    _s("Swift", LANG, "mobile_lang"),
    _s("Objective-C", LANG, "mobile_lang", ["objective c", "objc"]),
    _s("Dart", LANG, "mobile_lang"),
    _s("PHP", LANG, "scripting_lang"),
    _s("Ruby", LANG, "scripting_lang"),
    _s("Perl", LANG, "scripting_lang"),
    _s("R", LANG, "stats_lang", ["r programming", "rstudio", "r language"], cs_aliases=["R"]),
    _s("MATLAB", LANG, "stats_lang"),
    _s("SQL", LANG, None, ["structured query language"]),
    _s("Bash", LANG, "shell", ["shell scripting", "bash scripting", "shell script", "sh"]),
    _s("PowerShell", LANG, "shell"),
    _s("HTML", LANG, "markup", ["html5"]),
    _s("CSS", LANG, "markup", ["css3"]),
    _s("Solidity", LANG, None),
    _s("Verilog", LANG, "hdl", ["systemverilog"]),
    _s("VHDL", LANG, "hdl"),
    # ---------------- Frontend ----------------
    _s("React", FW, "frontend_fw", ["react.js", "reactjs", "react js"]),
    _s("Angular", FW, "frontend_fw", ["angularjs", "angular.js"]),
    _s("Vue.js", FW, "frontend_fw", ["vue", "vuejs", "vue js"]),
    _s("Svelte", FW, "frontend_fw", ["sveltekit"]),
    _s("Next.js", FW, "frontend_meta", ["nextjs", "next js"]),
    _s("Nuxt.js", FW, "frontend_meta", ["nuxt", "nuxtjs"]),
    _s("Redux", FW, "state_mgmt", ["redux toolkit"]),
    _s("Tailwind CSS", FW, "css_fw", ["tailwind", "tailwindcss"]),
    _s("Bootstrap", FW, "css_fw"),
    _s("Sass", FW, "css_fw", ["scss"]),
    _s("jQuery", FW, None),
    _s("Webpack", TOOL, "bundler"),
    _s("Vite", TOOL, "bundler"),
    # ---------------- Backend ----------------
    _s("Node.js", FW, "backend_js", ["node", "nodejs", "node js"]),
    _s("Express.js", FW, "backend_js", ["express", "expressjs"]),
    _s("NestJS", FW, "backend_js", ["nest.js"]),
    _s("Django", FW, "backend_py", ["django rest framework", "drf"]),
    _s("Flask", FW, "backend_py"),
    _s("FastAPI", FW, "backend_py", ["fast api"]),
    _s("Spring Boot", FW, "backend_jvm", ["spring", "springboot", "spring framework", "spring mvc"]),
    _s("Hibernate", FW, "orm"),
    _s("ASP.NET", FW, "backend_dotnet", ["asp.net core", ".net core", "dotnet", ".net"]),
    _s("Ruby on Rails", FW, "backend_ruby", ["rails", "ror"]),
    _s("Laravel", FW, "backend_php"),
    _s("GraphQL", CONCEPT, "api_style"),
    _s("REST API", CONCEPT, "api_style", ["rest", "restful", "rest apis", "restful api", "restful apis", "rest api design"]),
    _s("gRPC", CONCEPT, "api_style"),
    _s("Microservices", CONCEPT, None, ["microservice", "microservice architecture"]),
    _s("SQLAlchemy", FW, "orm"),
    _s("Prisma", FW, "orm"),
    # ---------------- Mobile ----------------
    _s("Android", FW, "mobile_platform", ["android development", "android sdk"]),
    _s("iOS", FW, "mobile_platform", ["ios development"]),
    _s("React Native", FW, "cross_platform"),
    _s("Flutter", FW, "cross_platform"),
    _s("Jetpack Compose", FW, "mobile_ui"),
    _s("SwiftUI", FW, "mobile_ui"),
    # ---------------- Databases ----------------
    _s("PostgreSQL", DB, "relational_db", ["postgres", "postgresql", "psql", "pgsql"]),
    _s("MySQL", DB, "relational_db"),
    _s("SQLite", DB, "relational_db"),
    _s("Oracle Database", DB, "relational_db", ["oracle db", "oracle sql", "pl/sql", "plsql"]),
    _s("SQL Server", DB, "relational_db", ["mssql", "microsoft sql server", "t-sql", "tsql"]),
    _s("MongoDB", DB, "nosql_db", ["mongo", "mongoose"]),
    _s("Cassandra", DB, "nosql_db", ["apache cassandra"]),
    _s("DynamoDB", DB, "nosql_db", ["amazon dynamodb"]),
    _s("Firebase", DB, "nosql_db", ["firestore"]),
    _s("Redis", DB, "cache"),
    _s("Memcached", DB, "cache"),
    _s("Elasticsearch", DB, "search_engine", ["elastic search", "elk", "opensearch"]),
    _s("Neo4j", DB, None),
    _s("Snowflake", DB, "warehouse"),
    _s("BigQuery", DB, "warehouse", ["google bigquery"]),
    _s("Redshift", DB, "warehouse", ["amazon redshift"]),
    # ---------------- Cloud & DevOps ----------------
    _s("AWS", CLOUD, "cloud", ["amazon web services", "ec2", "s3", "aws lambda", "lambda"]),
    _s("Azure", CLOUD, "cloud", ["microsoft azure"]),
    _s("Google Cloud", CLOUD, "cloud", ["gcp", "google cloud platform"]),
    _s("Docker", CLOUD, "containers", ["dockerfile", "docker compose", "docker-compose"]),
    _s("Kubernetes", CLOUD, "orchestration", ["k8s", "kubectl", "helm"]),
    _s("Terraform", CLOUD, "iac"),
    _s("Ansible", CLOUD, "iac"),
    _s("CI/CD", CLOUD, "cicd", ["ci cd", "continuous integration", "continuous deployment", "continuous delivery"]),
    _s("Jenkins", CLOUD, "cicd"),
    _s("GitHub Actions", CLOUD, "cicd"),
    _s("GitLab CI", CLOUD, "cicd", ["gitlab ci/cd"]),
    _s("Linux", CLOUD, None, ["unix", "ubuntu"]),
    _s("Nginx", CLOUD, "web_server"),
    _s("Apache Kafka", CLOUD, "messaging", ["kafka"]),
    _s("RabbitMQ", CLOUD, "messaging"),
    _s("Prometheus", CLOUD, "monitoring"),
    _s("Grafana", CLOUD, "monitoring"),
    # ---------------- Tools ----------------
    _s("Git", TOOL, "vcs", ["github", "gitlab", "bitbucket", "version control"]),
    _s("Jira", TOOL, "project_tool"),
    _s("Postman", TOOL, None),
    _s("Figma", TOOL, "design_tool"),
    _s("Adobe XD", TOOL, "design_tool"),
    _s("Excel", TOOL, "spreadsheet", ["microsoft excel", "ms excel", "advanced excel"]),
    _s("Tableau", TOOL, "bi_tool"),
    _s("Power BI", TOOL, "bi_tool", ["powerbi"]),
    _s("Jupyter", TOOL, None, ["jupyter notebook", "jupyterlab"]),
    _s("VS Code", TOOL, None, ["visual studio code", "vscode"]),
    _s("Selenium", TOOL, "testing_tool"),
    _s("Cypress", TOOL, "testing_tool"),
    _s("Jest", TOOL, "testing_tool"),
    _s("Pytest", TOOL, "testing_tool"),
    _s("JUnit", TOOL, "testing_tool"),
    _s("Unity", TOOL, "game_engine", ["unity3d"]),
    _s("AutoCAD", TOOL, "cad"),
    _s("SolidWorks", TOOL, "cad"),
    # ---------------- Data science & ML ----------------
    _s("Machine Learning", ML, "ml_core", ["ml", "machine-learning"]),
    _s("Deep Learning", ML, "ml_core", ["dl", "neural networks", "neural network"]),
    _s("Natural Language Processing", ML, "ml_domain", ["nlp", "text mining"]),
    _s("Computer Vision", ML, "ml_domain", ["cv", "image processing"]),
    _s("Generative AI", ML, "ml_domain", ["genai", "gen ai", "llm", "llms", "large language models"]),
    _s("Data Analysis", ML, "analytics", ["data analytics", "data analyst"]),
    _s("Data Visualization", ML, "analytics", ["data visualisation"]),
    _s("Statistics", ML, "analytics", ["statistical analysis", "probability"]),
    _s("Data Engineering", ML, "data_eng", ["etl", "data pipelines", "data pipeline"]),
    _s("TensorFlow", ML, "dl_fw", ["tensorflow 2", "tf.keras"]),
    _s("PyTorch", ML, "dl_fw", ["torch"]),
    _s("Keras", ML, "dl_fw"),
    _s("scikit-learn", ML, "ml_lib", ["sklearn", "scikit learn"]),
    _s("XGBoost", ML, "ml_lib", ["lightgbm", "catboost"]),
    _s("Pandas", ML, "data_lib"),
    _s("NumPy", ML, "data_lib", ["numpy"]),
    _s("Matplotlib", ML, "viz_lib", ["seaborn", "plotly"]),
    _s("OpenCV", ML, "cv_lib", ["cv2"]),
    _s("Hugging Face", ML, "nlp_lib", ["huggingface", "transformers library", "hugging face transformers"]),
    _s("spaCy", ML, "nlp_lib", ["spacy"]),
    _s("NLTK", ML, "nlp_lib"),
    _s("LangChain", ML, "llm_fw"),
    _s("Apache Spark", ML, "big_data", ["spark", "pyspark"]),
    _s("Hadoop", ML, "big_data", ["hdfs", "mapreduce"]),
    _s("Airflow", ML, "orchestration_data", ["apache airflow"]),
    _s("MLOps", ML, None, ["mlflow", "model deployment"]),
    # ---------------- Concepts / practices ----------------
    _s("Data Structures", CONCEPT, "cs_fundamentals", ["data structures and algorithms", "dsa"]),
    _s("Algorithms", CONCEPT, "cs_fundamentals", ["algorithm design"]),
    _s("Object-Oriented Programming", CONCEPT, "cs_fundamentals", ["oop", "oops", "object oriented programming", "object oriented design"]),
    _s("Operating Systems", CONCEPT, "cs_fundamentals", ["os concepts"]),
    _s("Computer Networks", CONCEPT, "cs_fundamentals", ["networking", "tcp/ip"]),
    _s("DBMS", CONCEPT, "cs_fundamentals", ["database management systems", "database design"]),
    _s("System Design", CONCEPT, None, ["distributed systems", "scalable systems", "high level design"]),
    _s("Unit Testing", CONCEPT, "testing", ["test driven development", "tdd", "automated testing"]),
    _s("Agile", CONCEPT, "methodology", ["scrum", "kanban", "agile methodology"]),
    _s("Cybersecurity", CONCEPT, "security", ["information security", "network security", "security"]),
    _s("Penetration Testing", CONCEPT, "security", ["ethical hacking", "vapt"]),
    _s("Blockchain", CONCEPT, None, ["web3", "smart contracts"]),
    _s("Embedded Systems", CONCEPT, "embedded", ["microcontrollers", "arduino", "raspberry pi"]),
    _s("IoT", CONCEPT, "embedded", ["internet of things"]),
    _s("UI/UX Design", CONCEPT, "design", ["ui design", "ux design", "user experience", "user interface design", "ui/ux"]),
    _s("Responsive Design", CONCEPT, "design", ["responsive web design"]),
    _s("SEO", CONCEPT, "marketing", ["search engine optimization"]),
    _s("Digital Marketing", CONCEPT, "marketing", ["social media marketing"]),
    _s("Product Management", CONCEPT, None, ["product roadmap"]),
    _s("Technical Writing", CONCEPT, None, ["documentation"]),
    # ---------------- Soft skills ----------------
    _s("Communication", SOFT, None, ["communication skills", "verbal communication", "written communication"]),
    _s("Leadership", SOFT, None, ["team leadership", "led a team"]),
    _s("Teamwork", SOFT, None, ["team player", "collaboration", "cross-functional collaboration"]),
    _s("Problem Solving", SOFT, None, ["problem-solving", "analytical skills", "critical thinking"]),
    _s("Time Management", SOFT, None),
    _s("Mentoring", SOFT, None, ["mentorship"]),
]

SKILL_BY_NAME: dict[str, SkillDef] = {s.name.lower(): s for s in SKILLS}

# Some short aliases are too ambiguous to trust inside free prose but are fine
# inside an explicit "Skills:" list. They are only used when list_context=True.
LIST_ONLY_ALIASES = {"py", "js", "ts", "ml", "dl", "cv", "sh", "node", "spring", "rest", "express",
                     "lambda", "s3", "security", "documentation", "networking", "probability", "torch",
                     "vue", "rails", "ror", "drf", "nuxt", "mongo", "github", "gitlab", "bitbucket",
                     "collaboration", "unix", "ubuntu", "spark", "elk", "dotnet", ".net", "helm",
                     "etl", "llm", "llms", "scrum", "kanban", "tdd", "oops"}

# Using the key skill demonstrably implies competence in the listed skills.
# Used by the matcher: a job asking for "SQL" is satisfied by a resume listing "PostgreSQL".
IMPLIES: dict[str, tuple[str, ...]] = {
    "PostgreSQL": ("SQL",), "MySQL": ("SQL",), "SQLite": ("SQL",), "Oracle Database": ("SQL",),
    "SQL Server": ("SQL",), "BigQuery": ("SQL",), "Snowflake": ("SQL",), "Redshift": ("SQL",),
    "React": ("JavaScript",), "Angular": ("TypeScript",), "Vue.js": ("JavaScript",), "Next.js": ("React", "JavaScript"),
    "Node.js": ("JavaScript",), "Express.js": ("Node.js", "JavaScript"), "NestJS": ("Node.js", "TypeScript"),
    "React Native": ("React", "JavaScript"), "Redux": ("React",),
    "Django": ("Python",), "Flask": ("Python",), "FastAPI": ("Python", "REST API"), "Pandas": ("Python",),
    "NumPy": ("Python",), "scikit-learn": ("Python", "Machine Learning"),
    "PyTorch": ("Deep Learning", "Machine Learning", "Python"), "TensorFlow": ("Deep Learning", "Machine Learning"),
    "Keras": ("Deep Learning", "Machine Learning"), "Deep Learning": ("Machine Learning",),
    "Spring Boot": ("Java",), "Hibernate": ("Java",), "Kotlin": (), "Jetpack Compose": ("Kotlin", "Android"),
    "SwiftUI": ("Swift", "iOS"), "Flutter": ("Dart",), "ASP.NET": ("C#",), "Unity": ("C#",),
    "Kubernetes": ("Docker",), "Tailwind CSS": ("CSS",), "Sass": ("CSS",), "Bootstrap": ("CSS",),
    "Hugging Face": ("Natural Language Processing",), "LangChain": ("Generative AI", "Python"),
    "OpenCV": ("Computer Vision",), "Apache Spark": ("Data Engineering",), "Airflow": ("Data Engineering",),
    "GitHub Actions": ("CI/CD",), "GitLab CI": ("CI/CD",), "Jenkins": ("CI/CD",), "Pytest": ("Unit Testing",),
    "Jest": ("Unit Testing",), "JUnit": ("Unit Testing",), "Laravel": ("PHP",), "Ruby on Rails": ("Ruby",),
}
