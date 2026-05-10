from pydantic import BaseModel, Field
from typing import List, Optional

# --- מבני בסיס ---

class RedFlag(BaseModel):
    clause_topic: str = Field(..., description="The topic of the problematic clause")
    risk_level: str = Field(..., description="Risk level: Low, Medium, or High")
    explanation: str = Field(..., description="Detailed explanation of the risk")
    recommendation: str = Field(..., description="Actionable advice to mitigate the risk")
    counter_clause: str = Field(..., description="A formally written, legally sound alternative clause the user can copy-paste to replace the bad one.")

class FinancialObligation(BaseModel):
    amount: float = Field(..., description="The dollar amount")
    currency: str = Field(..., description="Currency (e.g., USD, ILS)")
    description: str = Field(..., description="What the payment is for")
    due_date: Optional[str] = Field(None, description="When this must be paid")

# --- מבנים ספציפיים לכל סוג חוזה ---

class RentSpecifics(BaseModel):
    monthly_rent: Optional[float] = Field(None, description="The monthly rent amount")
    deposit_details: str = Field(..., description="Details regarding deposits and guarantees")
    maintenance_responsibility: str = Field(..., description="Who pays for repairs?")
    early_termination: bool = Field(..., description="Can the tenant leave early without penalty?")

class EmploymentSpecifics(BaseModel):
    base_salary: Optional[float] = Field(None, description="Gross base salary")
    non_compete_months: Optional[int] = Field(None, description="Non-compete duration in months")
    intellectual_property_waiver: bool = Field(..., description="Does employee waive IP rights?")

class NDASpecifics(BaseModel):
    duration_months: Optional[int] = Field(None, description="How long confidentiality lasts")
    permitted_disclosures: List[str] = Field(..., description="Who can see the info (e.g., lawyers)")
    survival_clause: bool = Field(..., description="Does confidentiality continue after the contract ends?")

class ServiceAgreementSpecifics(BaseModel):
    scope_of_work: str = Field(..., description="Summary of services provided")
    payment_terms: str = Field(..., description="Net-30, Upfront, etc.")
    termination_rights: str = Field(..., description="How can parties cancel?")

class PartnershipSpecifics(BaseModel):
    equity_split: str = Field(..., description="Ownership percentages")
    voting_rights: str = Field(..., description="How decisions are made")
    exit_strategy: str = Field(..., description="What happens if a partner leaves?")

class LoanSpecifics(BaseModel):
    principal_amount: Optional[float] = Field(None, description="The initial loan amount")
    interest_rate: Optional[float] = Field(None, description="Annual interest rate percentage")
    default_consequences: str = Field(..., description="What happens if the borrower doesn't pay?")

# --- התוצאה הסופית המאגדת את הכל ---

class ContractAnalysisResult(BaseModel):
    contract_type: str = Field(..., description="rent, employment, nda, service, partnership, or loan")
    overall_risk_score: int = Field(..., description="Risk score from 1 (Safe) to 100 (Dangerous)")
    executive_summary: str = Field(..., description="3-sentence professional summary")
    red_flags: List[RedFlag]
    financial_obligations: List[FinancialObligation]
    
    # נתונים ספציפיים לפי סוג החוזה
    rent_data: Optional[RentSpecifics] = None
    employment_data: Optional[EmploymentSpecifics] = None
    nda_data: Optional[NDASpecifics] = None
    service_data: Optional[ServiceAgreementSpecifics] = None
    partnership_data: Optional[PartnershipSpecifics] = None
    loan_data: Optional[LoanSpecifics] = None