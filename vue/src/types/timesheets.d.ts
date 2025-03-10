interface Timesheet extends ApiObject {
  date: string;
  start_time_am: string;
  end_time_am: string;
  start_time_pm: string;
  end_time_pm: string;
  duration: string;
  is_approved: boolean;
  data: CustomFormData;
  // -----
  internship_discipline_id?: number;  // we have this to use it on pup-up
  __reapprove?: boolean;
}
