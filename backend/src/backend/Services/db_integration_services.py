    
import json 
from langchain_groq import ChatGroq
from sqlalchemy import create_engine , text , inspect , select
from sqlalchemy.orm  import  Session
from  typing import Any
from backend.core.config import settings
from backend.core.logging import get_logger
from fastapi import HTTPException , status

logger = get_logger(__name__)
from backend.db.models import User ,  Integration, payment_table
from backend.core.encryption import encrypt_secret
#  Skip OpsPilot's own internal tables during auto-discovery
# beacuse when admin connect its db when inspector fetch all the table from all connected db 
# so thats why we here define alredy our internal db for avoid this 
_INTERNAL_TABLES = {
    "alembic_version",
    "organizations",
    "users",
    "conversations",
    "messages",
    "agent_runs",
    "tool_executions",
    "approvals",
    "integrations",
}

STANDARD_ORDER_FIELDS = [
    "order_number",
    "customer_code",
    "customer_name",
    "customer_email",
    "status",
    "total_amount",
    "days_since_delivery",
    "delivery_address",
    "cancellation_reason",
]

STANDARD_PAYMENT_FIELDS = [
    "order_number",
    "transaction_ref",
    "amount",
    "status",
    "refund_status",
    "refunded_amount",
    "refund_reason",
]


# Ensure PostgreSQL URLs use the psycopg v3 driver
def _normalize_postgres_url(database_url: str) -> str:
    url = database_url.strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url



# Test the DB connection and extract tables, columns, and foreign keys
def _inspect_database_schema(database_url : str)-> dict[str , Any]:
    # engine Obj  that manage teh communication between external db and py backend
    engine =  create_engine(
        database_url,
        connect_args={"connect_timeout": 5},
        pool_pre_ping=True
    )
    try : 
        # // if engine connected then, run  test query select 1  return successfull if conn 
        with  engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        inspector  = inspect(engine)
        tables_info : dict[str , Any] = {}

        for table in inspector.get_table_names():
            if table in _INTERNAL_TABLES:
                continue
            # fetch  columns
            cols = [{"name": col["name"] , "type":str(col["type"])}
            for col  in  inspector.get_columns(table)
            ]

            # fetch fk keys         
            fks = [
                {
                    "constrained_columns": fk["constrained_columns"],
                    "referred_table": fk["referred_table"],
                    "referred_columns": fk["referred_columns"],
                }
                for fk in inspector.get_foreign_keys(table)
            ]
            
            # append  in the table info dictionary
            tables_info[table] = {"columns": cols, "foreign_keys": fks}

        if not tables_info:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No business tables found in the provided database.",
            )
        logger.info("Discovered %d business tables in external DB", len(tables_info))
        return tables_info

            
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not connect to database: {exc}",
        )
    finally:
        engine.dispose()  # close  pooling

def _auto_map_payment_schema(
    discovered_schema : dict[str , Any],
) ->  tuple[str, dict[str, str | None]]:
    llm  =  ChatGroq(
        api_key=settings.GROQ_API_KEY,
        model=settings.LLM_MODEL,
        temperature=0
     )
    prompt = f"""You are a database schema mapper.
        Given these discovered database tables and columns:
        {json.dumps(discovered_schema, indent=2)}

        Identify if there is a payment, transaction, or billing/invoice table.
        If one exists, map its columns to these standard OpsPilot payment fields:
        {STANDARD_PAYMENT_FIELDS}

        If NO payment/transaction table exists, return {{"table_name": null, "field_mapping": {{}}}}.
        Return ONLY valid JSON:
        {{
        "table_name": "<exact_table_name_or_null>",
        "field_mapping": {{
            "order_number": "<col_or_null>",
            "transaction_ref": "<col_or_null>",
            "amount": "<col_or_null>",
            "status": "<col_or_null>",
            "refund_status": "<col_or_null>",
            "refunded_amount": "<col_or_null>",
            "refund_reason": "<col_or_null>"
        }}
        }}"""

        ## invoke LLm  
    raw = llm.invoke(prompt).content.strip()
    if raw.startswith("```"):
        raw = raw.strip("`").removeprefix("json").strip()
    
    try:
        parsed = json.loads(raw)
        table_name = parsed["table_name"]
        field_mapping = parsed["field_mapping"]
    except Exception:
        return None ,{} 

    if not  table_name or table_name not in discovered_schema:
        return None , {}

    valid_col  =  {c["name"] for c in discovered_schema[table_name]["columns"]}
    clean_mapping: dict[str, str | None] = {}

    for std_field , mapped_col in  field_mapping.items():
        if std_field in STANDARD_PAYMENT_FIELDS:
            clean_mapping[std_field] = mapped_col  if mapped_col in  valid_col else None


    return  table_name  , clean_mapping       

    
# Use LLM once during setup to detect the order table and map its columns
def _auto_map_order_schema(
    discovered_schema : dict[str ,  Any],
    preferred_table:str | None = None,
) ->  tuple[str, dict[str, str | None]]:
     
    #  llm model 
    llm  =  ChatGroq(
        api_key=settings.GROQ_API_KEY,
        model=settings.LLM_MODEL,
        temperature=0
     )

    hint = f"Preferred table: {preferred_table}." if preferred_table else ""

    prompt = f"""You are a database schema mapper.
       Given these discovered database tables and columns:
      {json.dumps(discovered_schema, indent=2)}

      {hint}
      Identify the main order table and map its columns to these standard OpsPilot fields:
      {STANDARD_ORDER_FIELDS}

      Return ONLY valid JSON in this exact format (use null if a column does not exist):
      {{
        "table_name": "<exact_table_name>",
        "field_mapping": {{
        "order_number": "<col_or_null>",
        "customer_code": "<col_or_null>",
        "customer_name": "<col_or_null>",
        "customer_email": "<col_or_null>",
        "status": "<col_or_null>",
        "total_amount": "<col_or_null>",
        "days_since_delivery": "<col_or_null>",
        "delivery_address": "<col_or_null>",
        "cancellation_reason": "<col_or_null>"
      }}
  }}"""

    raw = llm.invoke(prompt).content.strip()
    # print("llm response mapping" ,  raw.content())
    # remove the markdown codes 
    if raw.startswith("```"):
        raw = raw.strip("`").removeprefix("json").strip()

    try:
        # convert the json textinto py dict 
        parsed  = json.loads(raw)
        table_name = parsed['table_name']
        field_mapping =  parsed['field_mapping']
        logger.info("Auto-mapped order table '%s'", table_name)

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Failed to auto-map database schema.",
        )   
    
      # Verify table and mapped columns actually exist in the discovered schema
    if table_name not in discovered_schema:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Mapped table '{table_name}' does not exist.",
        )

    # fetch all valid cols from the  discovered_schema 
    valid_col = {c['name'] for c in discovered_schema[table_name]["columns"]}
    clean_mapping: dict[str, str | None] = {}
    
    # loop on  the  field_mapping -> LLm response  
    for std_field , mapped_col in  field_mapping.items():
        if std_field in STANDARD_ORDER_FIELDS:
            clean_mapping[std_field] = mapped_col if mapped_col in valid_col else None

        
    if not clean_mapping.get("order_number") or not clean_mapping.get("status"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not identify required order_number or status columns.",
        )

    return table_name, clean_mapping        
     

# Connect, inspect, auto-map, encrypt URL, and save integration for the Admin's org
def connect_database(
    db: Session,
    current_admin: User,
    database_url: str,
    preferred_table: str | None = None,
) -> Integration:
    # check its alredy admin add the db or not  
    existing = db.scalar(
        select(Integration).where(
            Integration.organization_id == current_admin.organization_id
        )
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A database integration already exists for your organization.",
        )

    database_url = _normalize_postgres_url(database_url)
    discovered_schema = _inspect_database_schema(database_url)
    table_name, field_mapping = _auto_map_order_schema(discovered_schema, preferred_table)
    payment_table_name , payment_field_mapping = _auto_map_payment_schema(discovered_schema)
    encrypted_url = encrypt_secret(database_url)

    integration = Integration(
        organization_id=current_admin.organization_id,
        connector_type="postgresql",
        encrypted_connection_url=encrypted_url,
        table_name=table_name,
        field_mapping=field_mapping,
        payment_table_name=payment_table_name,
        payment_field_mapping=payment_field_mapping,
        discovered_schema=discovered_schema,
        is_active=True,
    )
    db.add(integration)
    db.commit()
    db.refresh(integration)
    logger.info("Saved DB integration for org=%s (order_table=%s, payment_table=%s)", current_admin.organization_id, table_name, payment_table_name)
    return integration


# Fetch the active database integration for an organization
def get_org_integration(db: Session, organization_id: str) -> Integration:
    integration = db.scalar(
        select(Integration).where(
            Integration.organization_id == organization_id,
            Integration.is_active.is_(True),
        )
    )
    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No database integration configured for your organization.",
        )
    return integration


# Update (replace) an existing organization's database integration
def update_database(
    db: Session,
    current_admin: User,
    database_url: str,
    preferred_table: str | None = None,
) -> Integration:
    database_url = _normalize_postgres_url(database_url)
    integration = get_org_integration(db, current_admin.organization_id)

    discovered_schema = _inspect_database_schema(database_url)
    table_name, field_mapping = _auto_map_order_schema(discovered_schema, preferred_table)
    payment_table_name, payment_field_mapping = _auto_map_payment_schema(discovered_schema)

    integration.encrypted_connection_url = encrypt_secret(database_url)
    integration.table_name = table_name
    integration.field_mapping = field_mapping
    integration.payment_table_name = payment_table_name
    integration.payment_field_mapping = payment_field_mapping
    integration.discovered_schema = discovered_schema
    integration.is_active = True

    db.commit()
    db.refresh(integration)
    logger.info("Saved DB integration for org=%s (order_table=%s, payment_table=%s)", current_admin.organization_id, table_name, payment_table_name)
    return integration


# Disconnect (delete) the organization's database integration
def delete_database(db: Session, current_admin: User) -> dict[str, str]:
    integration = get_org_integration(db, current_admin.organization_id)
    db.delete(integration)
    db.commit()
    return {"message": "Database integration disconnected successfully."}