import { computed, ref, watch } from 'vue';
import { defineStore } from 'pinia';
import { cloneDeep } from 'lodash-es';

import { api } from '@/axios.ts';
import { storage } from '@/storage';
import { apply_umbrella_members } from '@/utils/places.ts';
import { tags_to_dict } from '@/utils/tags.ts';

export const useStore = defineStore('educationOffice', () => {
  const education = ref<Education | null>(null);
  const emailTemplates = ref<EmailTemplate[]>([]);
  const emails = ref<Email[]>([]);
  const emailPlans = ref<EmailPlan[]>([]);
  const programs = ref<Program[]>([]);
  const projects = ref<Project[]>([]);
  const projectInternships = ref<Internship[]>([]);
  const _projectPlaces = ref<ProjectPlace[]>([]);
  const questionings = ref<Questioning[]>([]);
  const students = ref<StudentUser[]>([]);
  const supervisors = ref<ProjectSupervisor[]>([]);
  const educationPlaces = ref<Place[]>([]);
  const educationPlacesLoaded = ref<boolean>(false);
  const projectPlacesLoaded = ref<boolean>(false);

  const selectedProjectId = ref<number | null>(null);
  const isLoading = ref<boolean>(false);

  const programInternshipMap = computed<Map<number, ProgramInternship>>(() => {
    if (!programs.value) {
      return new Map();
    }

    const internships = new Map<number, ProgramInternship>();

    programs.value.forEach((program) => {
      program.blocks.forEach((block) => {
        if (!block.internships || !block.internships.length) {
          return;
        }
        block.internships.forEach((internship) => {
          if (!internships.has(internship.id)) {
            internships.set(internship.id, {
              ...internship,
              Block: block,
            });
          }
        });
      });
    });

    return internships;
  });

  const project = computed<Project | undefined>(() => {
    // TODO: check this as it is causing recursive loop. fix it with cloneDeep(obj)) for now
    const selectedProject = cloneDeep(projects.value.find((p: Project) => p.id === selectedProjectId.value));

    if (!selectedProject) {
      return undefined;
    }

    selectedProject.periods = selectedProject.periods.map((period) => {
      period.ProgramInternship = programInternshipMap.value.get(period.program_internship);
      return period;
    });

    return selectedProject;
  });

  const projectStudents = computed<Student[]>(() => {
    if (!selectedProjectId.value || !students.value.length) {
      return [];
    }

    return students.value.reduce((arr, studentUser) => {
      studentUser.student_set
        .filter((student) => student.project === selectedProjectId.value)
        .forEach((student) => {
          arr.push({
            ...student,
            User: {
              ...studentUser,
              student_set: [], // just make the object smaller
            } as StudentUser,
          });
        });
      return arr;
    }, [] as Student[]);
  });

  const contacts = computed<Contact[]>(() => {
    const ids: Set<number> = new Set();
    const output: Contact[] = [];

    places.value.forEach((obj: Place) => {
      if (!obj.contacts || !obj.contacts.length) {
        return;
      }

      obj.contacts.forEach((contact: Contact) => {
        if (!ids.has(contact.id)) {
          ids.add(contact.id);
          output.push({
            ...contact,
            Place: {
              ...obj,
              contacts: [], // just make the object smaller
            },
          });
        }
      });
    });

    return output;
  });

  const placeTypeMap = computed<Map<number, PlaceType>>(() => {
    return (
      education.value?.place_types.reduce((map, placeType) => {
        map.set(placeType.id, placeType);
        return map;
      }, new Map()) || new Map()
    );
  });

  const places = computed<Place[]>(() => {
    return projectPlaces.value.map((obj) => obj.place);
  });

  const umbrellaPlaces = computed<Place[]>(() => (educationPlaces.value || []).filter((place) => place.is_umbrella));

  // The places page shows its table only once both place lists have arrived, so the
  // project places and the umbrella rows appear together instead of in two steps.
  const placesReady = computed<boolean>(() => educationPlacesLoaded.value && projectPlacesLoaded.value);

  // Umbrella places that are not offered to the selected project, presented as pseudo
  // project-place rows so the project-places table can show them next to the regular places.
  // Every umbrella is shown, also one whose member places are no project places of the
  // selected project: a new umbrella, or one whose last member was removed, has no project
  // place to appear from and must stay reachable to manage its members.
  const umbrellaProjectPlaceRows = computed<ProjectPlace[]>(() => {
    const offeredPlaceIds = new Set(projectPlaces.value.map((obj: ProjectPlace) => obj.place.id));

    return umbrellaPlaces.value
      .filter((place) => !offeredPlaceIds.has(place.id))
      .map(
        (place) =>
          ({
            place: {
              ...place,
              // -----
              Type: placeTypeMap.value.get(place.type as number) || undefined,
              // -----
              _tags_dict: tags_to_dict(place.tags),
            },
            // -----
            id: null,
            self: '',
            project: null,
            disciplines: [],
            availability_set: [],
            _periods: new Set<number>(),
          }) as unknown as ProjectPlace,
      );
  });

  const projectPlaces = computed<ProjectPlace[]>(() => {
    // Only the selected project's places: right after a project switch the previous
    // project's places are still loaded, and sending one of their ids (e.g. as an
    // email preview context) is refused by the API with a 403.
    return _projectPlaces.value
      .filter((obj) => obj.project === selectedProjectId.value)
      .map((obj) => ({
        ...obj,
        place: {
          ...obj.place,
          // -----
          Type: placeTypeMap.value.get(obj.place.type as number) || undefined,
          // -----
          _tags_dict: tags_to_dict(obj.place.tags),
        },
        // -----
        Disciplines: obj.disciplines.map((id: number) => disciplineMap.value.get(id)),
        // -----
        _periods: obj.availability_set.reduce((set, availability) => {
          if (availability.min > 0) {
            set.add(availability.period);
          }
          return set;
        }, new Set<number>()),
      }));
  });

  const projectPlacesWithInternships = computed<Set<number>>(() => {
    return projectInternships.value.reduce((set, obj) => {
      set.add(obj.project_place);
      return set;
    }, new Set<number>());
  });

  const projectStudentsWithInternships = computed<Set<number>>(() => {
    return projectInternships.value.reduce((set, obj) => {
      set.add(obj.student as number);
      return set;
    }, new Set<number>());
  });

  const projectPlaceMap = computed<Map<number, Place>>(() =>
    projectPlaces.value.reduce((map, obj) => {
      map.set(obj.id, obj.place);
      return map;
    }, new Map()),
  );

  const disciplineMap = computed<Map<number, Discipline>>(
    () =>
      education.value?.disciplines.reduce((map, discipline) => {
        map.set(discipline.id, discipline);
        return map;
      }, new Map()) || new Map(),
  );

  const blockMap = computed<Map<number, Track>>(() =>
    programs.value.reduce((map, program) => {
      program.blocks.forEach((block) => {
        map.set(block.id, block);
      });
      return map;
    }, new Map()),
  );

  const trackMap = computed<Map<number, Track>>(() =>
    programs.value.reduce((map, program) => {
      program.tracks.forEach((track) => {
        map.set(track.id, track);
      });
      return map;
    }, new Map()),
  );

  const periodMap = computed<Map<number, Period>>(() => {
    if (!project.value) {
      return new Map();
    }

    return project.value.periods.reduce((map, period) => {
      map.set(period.id, period);
      return map;
    }, new Map());
  });

  const projectMap = computed<Map<number, Project>>(() =>
    projects.value.reduce((map, project) => {
      map.set(project.id, project);
      return map;
    }, new Map()),
  );

  const studentMap = computed<Map<number, Student>>(() =>
    students.value.reduce((map, studentUser) => {
      studentUser.student_set
        .filter((student) => student.project === selectedProjectId.value)
        .forEach((student) => {
          map.set(student.id, {
            ...student,
            User: {
              ...studentUser,
              student_set: [], // just make the object smaller
            } as StudentUser,
          } as Student);
        });
      return map;
    }, new Map()),
  );

  const internships = computed<Internship[]>(() => {
    if (!project.value || !students.value.length) {
      return [];
    }

    return projectInternships.value.map((obj: Internship) => ({
      ...obj,
      // -----
      Student: studentMap.value.get(obj.student as number) || undefined,
      Track: trackMap.value.get(obj.track as number) || undefined,
      Period: periodMap.value.get(obj.period as number) || undefined,
      Discipline: disciplineMap.value.get(obj.discipline as number) || undefined,
      Place: projectPlaceMap.value.get(obj.project_place) || undefined,
      // -----
      _tags_dict: tags_to_dict(obj.tags),
    }));
  });

  async function fetchEducationPlaces() {
    educationPlaces.value = [];
    educationPlacesLoaded.value = false;

    if (!education.value) {
      return;
    }

    await api.get(education.value.rel_places).then((res) => {
      educationPlaces.value = res.data;
      educationPlacesLoaded.value = true;
    });
  }

  /**
   * Link and unlink member places of an umbrella place in one save.
   *
   * The API applies the whole change or none of it, so a failing place leaves the
   * umbrella as it was. The response updates the local place lists; no refetch is
   * needed, so an open dialog and the places table stay mounted.
   *
   * @param umbrella - The umbrella place.
   * @param changes - The place ids to add and to remove.
   * @returns The umbrella place with its updated member places.
   */
  async function setUmbrellaMembers(umbrella: Place, changes: UmbrellaMemberChanges): Promise<Place> {
    const { data } = await api.post<Place>(`${umbrella.self}members/`, changes);
    const places = apply_umbrella_members(educationPlaces.value, umbrella, data.children || [], changes);
    const placesById = new Map(places.map((place) => [place.id, place]));

    educationPlaces.value = places;
    _projectPlaces.value = _projectPlaces.value.map((row) => {
      const updated = placesById.get(row.place.id);
      return updated ? { ...row, place: updated } : row;
    });

    return data;
  }

  /**
   * Drop every collection that belongs to a single project.
   *
   * `init()` refetches them one request at a time, so without this the views keep
   * showing the previous project's rows (or an empty table once the first fetcher
   * clears its own ref) until each request lands. Clearing up front lets the tables
   * show their loading state instead.
   */
  function clearProjectData() {
    students.value = [];
    projectInternships.value = [];
    _projectPlaces.value = [];
    projectPlacesLoaded.value = false;
    questionings.value = [];
    emails.value = [];
    emailPlans.value = [];
    supervisors.value = [];
  }

  async function init() {
    isLoading.value = true;
    clearProjectData();
    await fetchStudents();
    await fetchEducationPlaces();
    await fetchProjectPlaces();
    await fetchInternships();
    await fetchSupervisors();
    await fetchEmails();
    await fetchEmailPlans();
    isLoading.value = false;
  }

  async function fetchEmailTemplates() {
    if (!education.value) {
      return;
    }

    await api.get(education.value.rel_email_templates).then((res) => {
      emailTemplates.value = res.data.map((obj: EmailTemplate) => ({
        ...obj,
        // -----
        _tags_dict: tags_to_dict(obj.tags),
      }));
    });
  }

  async function fetchEmails() {
    emails.value = [];

    if (!project.value) {
      return;
    }

    await api.get(project.value.rel_emails).then((res) => {
      emails.value = res.data.map((obj: Email) => ({
        ...obj,
        // -----
        _tags_dict: tags_to_dict(obj.tags),
      }));
    });
  }

  async function fetchEmailPlans() {
    emailPlans.value = [];

    if (!project.value) {
      return;
    }

    await api.get(project.value.rel_email_plans).then((res) => {
      emailPlans.value = res.data;
    });
  }

  async function fetchInternships() {
    projectInternships.value = [];

    if (!project.value) {
      return;
    }

    await api.get(project.value.rel_internships).then((res) => {
      // Non-array payloads (e.g. error responses) must not reach the internships
      // computed — it maps over this ref unconditionally.
      projectInternships.value = Array.isArray(res.data) ? res.data : [];
    });
  }

  async function fetchProjectPlaces() {
    _projectPlaces.value = [];
    projectPlacesLoaded.value = false;

    if (!project.value) {
      return;
    }

    await api.get(project.value.rel_places).then((res) => {
      _projectPlaces.value = res.data;
      projectPlacesLoaded.value = true;
    });
  }

  async function fetchQuestionings() {
    questionings.value = [];

    if (!project.value) {
      return;
    }

    await api.get(project.value.rel_questionings).then((res) => {
      questionings.value = res.data.map(
        (obj: Questioning) =>
          ({
            ...obj,
            Period: periodMap.value.get(obj.period as number) || undefined,
          }) as Questioning,
      );
    });
  }

  async function fetchStudents() {
    students.value = [];

    if (!project.value) {
      return;
    }

    const projectIds = projects.value.reduce((set, project) => {
      set.add(project.id);
      return set;
    }, new Set<number>());

    await api.get(project.value.rel_students).then((res) => {
      students.value = res.data.map(
        (obj: StudentUser) =>
          ({
            ...obj,
            student_set: obj.student_set
              .filter((student: Student) => projectIds.has(student.project as number))
              .map(
                (student: Student) =>
                  ({
                    ...student,
                    Project: projectMap.value.get(student.project as number),
                    Track: trackMap.value.get(student.track as number),
                    Block: blockMap.value.get(student.block as number),
                    // -----
                    _tags_dict: tags_to_dict(student.tags),
                  }) as Student,
              ),
          }) as StudentUser,
      );
    });
  }

  async function fetchSupervisors() {
    supervisors.value = [];
    if (!project.value) {
      return;
    }
    await api.get(project.value.rel_supervisors).then((res) => {
      supervisors.value = res.data.map((obj: ProjectSupervisor) => ({
        ...obj,
        // -----
        User: {
          ...obj.user,
          student_set: [], // just make the object smaller
        } as UserLastLogin,
      }));
    });
  }

  function setData(djangoEducation: Education, djangoPrograms: Program[], djangoProjects: Project[]) {
    education.value = djangoEducation;
    programs.value = djangoPrograms;
    projects.value = djangoProjects.sort((a, b) => b.name.localeCompare(a.name));

    const selectedProjectStorageKey = `metis.${education.value.code}.selectedProjectId`;
    selectedProjectId.value = storage.get(selectedProjectStorageKey) || djangoProjects[0]?.id || null;
  }

  function updateCollection(type: string, action: string, obj: ApiObject) {
    let collection: ApiObject[] = [];

    switch (type) {
      case 'contact': {
        // Contacts belong to project places or to the umbrella places of the education.
        const projectId = (obj as Contact).place;
        const projectPlace = _projectPlaces.value.find((row) => row.place.id === projectId);
        collection = projectPlace
          ? (projectPlace.place.contacts as Contact[])
          : (educationPlaces.value.find((place) => place.id === projectId)?.contacts as Contact[]) || [];
        break;
      }
      case 'emailTemplate':
        collection = emailTemplates.value as EmailTemplate[];
        break;
      case 'emailPlan':
        collection = emailPlans.value as EmailPlan[];
        break;
      case 'projectInternship':
        collection = projectInternships.value as Internship[];
        break;
      case 'projectPlace':
        collection = _projectPlaces.value as ProjectPlace[];
        break;
      case 'place':
        collection = educationPlaces.value as ApiObject[];
        break;
      case 'questioning':
        collection = questionings.value as Questioning[];
        break;
      case 'student':
        if (action == 'insert' || action == 'update') {
          // Students have nested Student objects in student_set
          // Instead of trying to update the complex structure, just refetch
          fetchStudents();
          return;
        }
        collection = students.value as StudentUser[];
        break;
      case 'supervisor':
        if (action == 'insert') {
          fetchSupervisors();
          return;
        }
        collection = supervisors.value as ProjectSupervisor[];
        break;
      default:
        break;
    }

    const idx: number = collection.findIndex((row: ApiObject) => row.id === obj.id);

    switch (action) {
      case 'insert':
        collection.push(cloneDeep(obj));
        break;
      case 'update':
        // The object can be missing from the list (e.g. a place created in this session
        // before the education places were refreshed); never assign to an absent row.
        if (idx !== -1) {
          Object.assign(collection[idx], cloneDeep(obj));
        }
        break;
      case 'remove':
        collection.splice(idx, 1);
        break;
      default:
        break;
    }
  }

  function createObj(type: string, obj: ApiObject) {
    updateCollection(type, 'insert', obj);
  }

  function updateObj(type: string, obj: ApiObject) {
    updateCollection(type, 'update', obj);
  }

  function deleteObj(type: string, obj: ApiObject) {
    updateCollection(type, 'remove', obj);
  }

  watch(selectedProjectId, (val, oldVal) => {
    if (val && val !== oldVal) {
      if (education.value) {
        const selectedProjectStorageKey = `metis.${education.value?.code}.selectedProjectId`;
        storage.set(selectedProjectStorageKey, val);
      }
      init();
    }
  });

  // The places of the education do not depend on the selected project.
  watch(education, (val) => {
    if (val) {
      fetchEducationPlaces();
    }
  });

  return {
    init,
    fetchStudents,
    fetchInternships,
    fetchEmailTemplates,
    fetchEmails,
    fetchEmailPlans,
    fetchEducationPlaces,
    setUmbrellaMembers,
    fetchProjectPlaces,
    fetchQuestionings,
    fetchSupervisors,
    setData,
    createObj,
    updateObj,
    deleteObj,
    education,
    contacts,
    emailTemplates,
    emails,
    emailPlans,
    internships,
    isLoading,
    places,
    educationPlaces,
    umbrellaPlaces,
    umbrellaProjectPlaceRows,
    placesReady,
    programs,
    projects,
    project,
    projectPlaces,
    projectPlacesWithInternships,
    projectStudents,
    projectStudentsWithInternships,
    questionings,
    selectedProjectId,
    students,
    supervisors,
    blockMap,
    disciplineMap,
    projectMap,
    trackMap,
  };
});
