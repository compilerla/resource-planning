FROM resource_planning:latest

# Explicitly declare args so the BuildKit parser can resolve them in --mount flags
ARG USER_UID=1000
ARG USER_GID=1000
ARG PIP_CACHE_DIR="/$USER/.cache/pip"

USER root

# Install standard OS dependencies
RUN apt-get update && export DEBIAN_FRONTEND=noninteractive && \
    apt-get -y install --no-install-recommends curl git sqlite3 && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

USER $USER

# copy only minimal files needed for dev dependency installs
COPY .git .git
COPY pyproject.toml pyproject.toml
# ensure setuptools_scm can run git commands
RUN git config --global --add safe.directory /$USER/app

# this RUN command uses pipcache
# setting uid,gid here is critical, as otherwise the Buildkit cache is mounted as root
# even though we are running in the context of non-root $USER
RUN --mount=type=cache,id=pipcache,target=${PIP_CACHE_DIR},uid=${USER_UID},gid=${USER_GID} \
     pip install --user -e .[dev,test]
