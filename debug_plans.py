import json

from metis.models.emails import EmailPlan
from metis.services.email_recipients import EmailRecipientService


plans = EmailPlan.objects.filter(id__in=[5, 6])
print(f"Found {plans.count()} plans.")

for plan in plans:
    print(f"\n--- Plan ID {plan.id} ---")
    print(f"Subject: {plan.subject}")
    print(f"Send At: {plan.send_at}")
    print(f"Is Draft: {plan.is_draft}")
    try:
        filters_dict = plan.recipient_filters
        print(f"Recipient Filters: {json.dumps(filters_dict, indent=2)}")

        # Verify specific fields are gone
        if plan.id == 6:
            # Check if block_ids are present in the JSON
            if "block_ids" in filters_dict and filters_dict["block_ids"]:
                print("WARNING: block_ids key still present and not empty in ID 6")
            elif "block_ids" in filters_dict:
                print("INFO: block_ids key present but empty/null in ID 6")
            else:
                print("SUCCESS: block_ids key is absent in ID 6")

        filters = plan.get_recipient_filters()
        recipients = EmailRecipientService.get_recipients(plan.project, filters)
        print(f"Calculated Recipient Count: {len(recipients)}")

        print("Recipients (first 5):")
        for user in recipients[:5]:
            print(f" - {user.first_name} {user.last_name} <{user.email}>")

    except Exception as e:
        print(f"Error: {e}")
