# Optional Bash completion; source this installed asset in place (do not copy it).
# Bash 3.2-compatible syntax. Never invokes the venv-bootstrapping wrapper.
_queuetie_completion_helper="$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)/shell_completion.py"

_queuetie_complete() {
    local current previous candidate prefix path kind
    COMPREPLY=()
    current=${COMP_WORDS[COMP_CWORD]}
    previous=''
    if (( COMP_CWORD > 0 )); then
        previous=${COMP_WORDS[COMP_CWORD-1]}
    fi
    prefix=''
    path=$current
    kind=''
    case "$previous" in
        --root|--provider-directory|--trust-store|--trust-directory) kind=directory ;;
        --message-file|--description-file|--model-spec-file|--user-config|--suite) kind=file ;;
    esac
    case "$current" in
        --root=*|--provider-directory=*|--trust-store=*|--trust-directory=*) kind=directory; prefix=${current%%=*}=; path=${current#*=} ;;
        --message-file=*|--description-file=*|--model-spec-file=*|--user-config=*|--suite=*) kind=file; prefix=${current%%=*}=; path=${current#*=} ;;
    esac
    if [[ -n $kind ]]; then
        while IFS= read -r candidate; do
            [[ -n $candidate ]] && COMPREPLY[${#COMPREPLY[@]}]="$prefix$candidate"
        done < <(if [[ $kind == directory ]]; then compgen -d -- "$path"; else compgen -f -- "$path"; fi)
        return 0
    fi
    while IFS= read -r candidate; do
        [[ -n $candidate ]] && COMPREPLY[${#COMPREPLY[@]}]="$candidate"
    done < <("${QUEUETIE_COMPLETION_PYTHON:-python3}" -I -B "$_queuetie_completion_helper" \
             "${COMP_WORDS[@]:1:COMP_CWORD}" 2>/dev/null)
    return 0
}

complete -o filenames -F _queuetie_complete queuetie ./queuetie
