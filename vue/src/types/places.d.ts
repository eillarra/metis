interface AddressData {
  address: string;
  postcode: string;
  city: string;
}

interface Address extends ApiObject {
  self: ApiEndpoint;
  address: string;
  postcode: string;
  city: string;
  country: string;
  mapbox_feature?: object;
}

interface PhoneNumber extends ApiObject {
  self: ApiEndpoint;
  type: string;
  number: string;
}

interface PlaceType extends ApiObject {
  name: string;
}

interface PlaceLocation extends ApiObject {
  code: string;
  name: string;
}

interface PlaceChild {
  id: number;
  name: string;
  code: string;
  location?: number | null;
  location_name?: string | null;
}

interface Place extends ApiObject {
  self: ApiEndpoint;
  rel_addresses: ApiEndpoint;
  rel_contacts: ApiEndpoint;
  rel_files: ApiEndpoint;
  rel_phone_numbers: ApiEndpoint;
  rel_remarks: ApiEndpoint;
  rel_texts: ApiEndpoint;
  parent: number | null;
  parent_name?: string | null;
  is_umbrella: boolean;
  children: PlaceChild[];
  education: number;
  location: number;
  type: number;
  name: string;
  code: string;
  default_language: 'nl' | 'en';
  addresses: Address[];
  contacts: Contact[];
  phone_numbers: PhoneNumber[];
  updated_at: string;
  updated_by: UserTiny | null;
  remark_count: number;
  is_flagged: boolean;
  tags: Tags;
  info_sheet: CustomFormData;
  // -----
  Location?: PlaceLocation;
  Type?: PlaceType;
  // -----
  _tags_dict?: TagsDict;
}

interface ProjectPlaceTiny extends ApiObject {
  self: ApiEndpoint;
  rel_form_responses: ApiEndpoint;
  rel_remarks: ApiEndpoint;
  project: number;
  place: number;
  disciplines: number[];
  availability_set: ProjectPlaceAvailability[];
  updated_at: string;
  updated_by: UserTiny | null;
  remark_count: number;
  // -----
  Disciplines?: Discipline[];
  Place?: Place;
  Project?: Project;
  // -----
  _periods?: Set<number>;
}

interface ProjectPlace extends ProjectPlaceTiny {
  place: Place;
}

interface ProjectPlaceAvailability extends ApiObject {
  period: number;
  min: number;
  max: number;
  // -----
  Period?: Period;
}

interface ProjectPlaceOption {
  value: number;
  label: string;
  place_id: number;
  caption: string;
  disciplines?: string; // Discipline names for display
}

interface Contact extends ApiObject {
  self: ApiEndpoint;
  rel_remarks: ApiEndpoint;
  user: UserLastLogin;
  is_admin: boolean;
  is_mentor: boolean;
  remark_count: number;
  place: number;
  email_addresses: EmailAddressObject[];
  updated_at: string;
  updated_by: UserTiny | null;
  // -----
  Place?: Place;
}

interface ContactPlace {
  id: number;
  name: string;
}

interface ContactFlags {
  is_admin?: boolean;
  is_mentor?: boolean;
}

interface UmbrellaMemberChanges {
  add: number[];
  remove: number[];
}
