interface EvaluationPeriod {
  intermediate: number;
  name: string;
  is_final: boolean;
  start_at: Date;
  end_at: Date;
  deadline_at: Date;
  start: string;
  end: string;
  deadline: string;
}

interface EvaluationPointsConfig {
  max: number;
  min: number;
  step: number;
}

interface EvaluationScore {
  value: str | null;
  label: Translation;
  points: number | null;
  only_for_global_score: boolean;
}

interface EvaluationItem {
  value: string;
  label: Translation;
  description: Translation | null;
  score_type: 'score' | 'yes_no' | 'points';
  score_help_texts: [string, Translation][];
  score_config: object | EvaluationPointsConfig;
}

interface EvaluationSection {
  code: string;
  title: Translation | null;
  description: Translation | null;
  items: EvaluationItem[];
  cross_items: EvaluationItem[];
  with_score: boolean;
  with_remarks: boolean;
}

interface EvaluationFormDefinition {
  title: Translation | null;
  description: Translation | null;
  intermediate_evaluations: number;
  scores: EvaluationScore[];
  sections: EvaluationSection[];
  with_global_remarks: boolean;
}

interface EvaluationForm extends ApiObjectUpdated {
  definition: EvaluationFormDefinition;
  period: number;
  has_self_evaluations: boolean;
  // -----
  Period?: Period;
}

interface EvaluationData {
  global_score: string | null | undefined;
  sections: {
    [key: string]: {
      score: string | null | undefined;
      scores: {
        [key: string]: [string | number, null, string | null, string | null];
      };
      remarks?: string;
    };
  };
  global_remarks?: string;
}
