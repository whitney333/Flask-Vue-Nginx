from models.tenant_model import Tenant
from models.user_model import Users
from models.artist_model import Artists
from flask import jsonify, request
from datetime import datetime, timezone
from firebase_admin import auth
from mongoengine.queryset.visitor import Q
from mongoengine.errors import NotUniqueError, ValidationError
from bson import ObjectId
import uuid
import traceback
import re


EMAIL_REGEX = r"^[\w\.-]+@[\w\.-]+\.\w+$"
COUNTRY_CODE_REGEX = r"[A-Z]{2}"

class AdminTenantController:
    def __init__(self, admin):
        self.admin = admin

    @staticmethod
    def parent_company_id(tenant):
        """
        get the parent company id without loading the parent document
        :return: id string or None
        """
        parent_id = tenant.to_mongo().get("parent_company")
        return str(parent_id) if parent_id else None

    @classmethod
    def parent_company_names(cls, tenants):
        """
        get the names of all parent companies with a single query
        :return: dict of parent company id to name
        """
        parent_ids = {cls.parent_company_id(tenant) for tenant in tenants} - {None}
        if not parent_ids:
            return {}
        parents = Tenant.objects(id__in=list(parent_ids)).only("id", "tenant_name")
        return {str(parent.id): parent.tenant_name for parent in parents}

    @classmethod
    def parse_company_fields(cls, data):
        """
        validate located_country and parent_company from the request body
        :return: dict with only the fields that were sent
        :raises ValueError: when a value is invalid
        """
        fields = {}

        if "located_country" in data:
            country = cls.normalize(data["located_country"])
            if country and not re.fullmatch(COUNTRY_CODE_REGEX, country):
                raise ValueError("located_country must be a two-letter uppercase country code")
            fields["located_country"] = country

        if "parent_company" in data:
            parent_id = cls.normalize(data["parent_company"])
            parent = None
            if parent_id:
                if ObjectId.is_valid(parent_id):
                    parent = Tenant.objects(id=parent_id).first()
                if not parent:
                    raise ValueError("Parent company not found")
            fields["parent_company"] = parent

        return fields

    @staticmethod
    def validation_message(error):
        """
        get readable text from a mongoengine ValidationError
        """
        details = error.to_dict()
        return "; ".join(str(message) for message in details.values()) or str(error)

    @classmethod
    def getAllTenants(cls):
        """
            Get all tenants
            :return:
        """
        try:
            tenant_id = request.args.get("tenant_id")
            tenant_name = request.args.get("tenant_name")
            status = request.args.get("status")
            sort_field = request.args.get("sort", "tenant_id")
            order = request.args.get("order", "asc")

            page = int(request.args.get("page", 1))
            limit = int(request.args.get("limit", 10))

            # Query building
            query = {}
            if tenant_id:
                query["tenant_id"] = tenant_id
            if tenant_name:
                query["tenant_name__icontains"] = tenant_name
            if status:
                query["status__iexact"] = status

            tenants_query = Tenant.objects(**query)

            # sort case-insensitively; tenant_id breaks ties so rows never repeat or go missing between pages
            direction = "-" if order == "desc" else ""
            sort_keys = [f"{direction}{sort_field}"]
            if sort_field != "tenant_id":
                sort_keys.append("tenant_id")
            tenants_query = tenants_query.collation({"locale": "en", "strength": 2}).order_by(*sort_keys)

            # pagination
            total = tenants_query.count()
            tenants = list(tenants_query.skip((page - 1) * limit).limit(limit))
            parent_names = cls.parent_company_names(tenants)

            result = []
            for c in tenants:
                result.append({
                    "tenant_id": str(c.id) if c.id else None,
                    "tenant_number": c.tenant_id,
                    "tenant_name": str(c.tenant_name) if c.tenant_name else None,
                    "created_at": c.created_at,
                    "updated_at": c.updated_at,
                    "website": c.website,
                    "email": c.email,
                    "status": c.status,
                    "closed_at": c.closed_at,
                    "located_country": c.located_country,
                    "parent_company": cls.parent_company_id(c),
                    "parent_company_name": parent_names.get(cls.parent_company_id(c))
                })

            return jsonify({
                "message": "success",
                "total": total,
                "page": page,
                "limit": limit,
                "count": len(result),
                "data": result
            }), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @classmethod
    def getSingleTenant(cls, tenant_id):
        """
        get single tenant (admin use)
        :return:
        """
        try:
            tenant = Tenant.objects(id=tenant_id).first()
            if not tenant:
                return jsonify({
                    "error": "Tenant not found"
                }), 404

            result = {
                "tenant_id": str(tenant.id) if tenant.id else None,
                "tenant_number": tenant.tenant_id,
                "tenant_name": str(tenant.tenant_name) if tenant.tenant_name else None,
                "created_at": tenant.created_at,
                "updated_at": tenant.updated_at,
                "website": tenant.website,
                "email": tenant.email,
                "status": tenant.status,
                "closed_at": tenant.closed_at,
                "located_country": tenant.located_country,
                "parent_company": cls.parent_company_id(tenant),
                "parent_company_name": cls.parent_company_names([tenant]).get(cls.parent_company_id(tenant))
            }

            return jsonify({
                "message": "success",
                "data": result
            }), 200
        except Exception as e:
            return jsonify({
                "error": str(e)
            }), 500

    def is_valid_email(email: str) -> bool:
        if not email:
            # allow empty
            return True
        regex = r"^[a-zA-Z0-9_.+\-]+@[a-zA-Z0-9\-]+\.[a-zA-Z0-9\-\.]+$"
        return re.match(regex, email) is not None

    @classmethod
    def cancelTenant(cls, tenant_id):
        try:
            token = request.headers.get("Authorization")
            if not token or not token.startswith("Bearer "):
                return jsonify({"error": "Missing or invalid token"}), 401

            id_token = token.split(" ")[1]
            decoded_token = auth.verify_id_token(id_token)
            uid = decoded_token["uid"]

            # get user
            user = Users.objects(firebase_id=uid).first()
            if not user or not user.admin:
                return jsonify({"error": "Unauthorized"}), 403

            # get tenant
            tenant = Tenant.objects(id=tenant_id).first()

            if not tenant:
                return jsonify({"error": "Tenant not found"}), 404

            # soft delete
            tenant.status = "closed"
            tenant.closed_at = datetime.now()
            tenant.save()

            return jsonify({
                "status": "success",
                "message": f"Tenant {tenant.tenant_name} deleted."
            }), 200

        except Exception as e:
            return jsonify({
                "error": str(e)
            }), 500

    @staticmethod
    def normalize(value):
        """
        remove "", and strip
        :param value:
        :return:
        """
        if value is None:
            return None

        value = str(value).strip()

        if value == "":
            return None

        return value

    @classmethod
    def addTenant(cls):
        """
        add a new tenant
        :return:
        """
        try:
            data = request.get_json()
            # print(data)

            tenant_name = cls.normalize(data.get("tenant_name"))
            website = cls.normalize(data.get("website"))
            email = cls.normalize(data.get("email"))

            if not tenant_name:
                return jsonify({
                    "error": "tenant name is required"
                }), 400

            if email and not re.match(EMAIL_REGEX, email):
                return jsonify({
                    "error": "Invalid email format"
                }), 400

            try:
                company_fields = cls.parse_company_fields(data)
            except ValueError as e:
                return jsonify({"error": str(e)}), 400
            # print("tenant_name:", repr(tenant_name))
            # print("website:", repr(website))
            # print("email:", repr(email))

            # check duplication
            duplicate_fields = {}
            if Tenant.objects(tenant_name__iexact=tenant_name).first():
                duplicate_fields["tenant_name"] = tenant_name

            if website and Tenant.objects(website__iexact=website).first():
                duplicate_fields["website"] = website

            if email and Tenant.objects(email__iexact=email).first():
                duplicate_fields["email"] = email

            if duplicate_fields:
                return jsonify({
                    "error": "Tenant already exists",
                    "duplicate_fields": list(duplicate_fields.keys()),
                    "duplicate_values": duplicate_fields
                }), 409

            # find the latest tenant number
            last_tenant = Tenant.objects().order_by("-tenant_id").first()
            new_number = (last_tenant.tenant_id + 1) if last_tenant else 1

            new_tenant = Tenant(
                tenant_name = tenant_name,
                tenant_id = new_number,
                website = website,
                email = email,
                **company_fields
            )
            try:
                new_tenant.save()
            except ValidationError as e:
                return jsonify({"error": cls.validation_message(e)}), 400

            return jsonify({
                "message": "Tenant created successfully",
                "tenant": {
                    "id": str(new_tenant.id),
                    "tenant_id": new_tenant.tenant_id,
                    "tenant_name": new_tenant.tenant_name,
                    "created_at": new_tenant.created_at,
                    "updated_at": new_tenant.updated_at,
                    "website": new_tenant.website,
                    "email": new_tenant.email,
                    "located_country": new_tenant.located_country,
                    "parent_company": cls.parent_company_id(new_tenant)
                }
            }), 201

        except Exception as e:
            # print(traceback.format_exc())
            return jsonify({
                "error": str(e)
            }), 500

    @classmethod
    def updateTenant(cls, tenant_id):
        """
        modify tenant details: name, website, email, status, located_country, parent_company
        :return:
        """
        try:
            data = request.get_json()

            tenant = Tenant.objects(id=tenant_id).first()
            if not tenant:
                return jsonify({"error": "Tenant not found"}), 404

            tenant_name = data.get("tenant_name")
            website = data.get("website")
            email = data.get("email")
            status = data.get("status")

            # tenant_name check
            if not tenant_name:
                return jsonify({"error": "tenant_name is required"}), 400
            # email check
            if email and not cls.is_valid_email(email):
                return jsonify({"error": "Invalid email format"}), 400
            # double check if email has been used
            if email and Tenant.objects(email=email, id__ne=tenant.id).first():
                return jsonify({"error": "Email already used by another tenant"}), 409
            try:
                company_fields = cls.parse_company_fields(data)
            except ValueError as e:
                return jsonify({"error": str(e)}), 400
            if status in ["active", "suspended", "closed"]:
                tenant.status = status
                if status == "closed":
                    tenant.closed_at = datetime.now()
                else:
                    tenant.closed_at = None

            # update value
            tenant.tenant_name = tenant_name
            tenant.website = website
            tenant.email = email
            for field, value in company_fields.items():
                setattr(tenant, field, value)
            tenant.updated_at = datetime.now()
            try:
                tenant.save()
            except ValidationError as e:
                return jsonify({"error": cls.validation_message(e)}), 400

            return jsonify({
                "message": "Tenant updated successfully",
                "tenant": {
                    "_id": str(tenant.id),
                    "tenant_name": tenant.tenant_name,
                    "website": tenant.website,
                    "email": tenant.email,
                    "status": tenant.status,
                    "created_at": tenant.created_at,
                    "updated_at": tenant.updated_at,
                    "closed_at": tenant.closed_at,
                    "located_country": tenant.located_country,
                    "parent_company": cls.parent_company_id(tenant)
                }
            }), 200

        except Exception as e:
            return jsonify({
                "error": str(e)
            }), 500

    @classmethod
    def getTenantsList(cls):
        """
        Get all active tenants for dropdown list
        :return:
        """
        try:

            tenants = Tenant.objects(status__iexact="active").only("id", "tenant_name").collation(
                # strength=2 stands for case insensitive
                {'locale': 'en', 'strength': 2}
            ).order_by("tenant_name")

            result = [
                {
                    "id": str(c.id),
                    "tenant_name": c.tenant_name.lower() if c.tenant_name else None
                }
                for c in tenants
            ]

            return jsonify({
                "message": "success",
                "data": result
            }), 200

        except Exception as e:
            return jsonify({
                "err": str(e)
            }), 500
