{{/*
Labels on every object.
*/}}
{{- define "demo-api.labels" -}}
{{ include "demo-api.selectorLabels" . }}
app.kubernetes.io/part-of: corestack
{{- end }}

{{/*
Labels that connect the Deployment and the Service to the pods.
The Deployment selector is immutable: changing these labels later
requires deleting and recreating the Deployment.
*/}}
{{- define "demo-api.selectorLabels" -}}
app.kubernetes.io/name: {{ .Chart.Name }}
{{- end }}

{{/*
Image tag: values.image.tag, or the chart's appVersion when empty.
*/}}
{{- define "demo-api.tag" -}}
{{ .Values.image.tag | default .Chart.AppVersion }}
{{- end }}
